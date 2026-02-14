import os
import time
import json
import re
import requests
import warnings
from datetime import datetime
from dotenv import load_dotenv

# Ignora avisos de depreciação
warnings.filterwarnings("ignore")

# Bibliotecas de Interface e PDF
from rich.console import Console
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.align import Align
from fpdf import FPDF

# Bibliotecas de Scraping e IA
from playwright.sync_api import sync_playwright
import google.generativeai as genai

# --- CONFIGURAÇÕES ---
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

# Palavras-chave para filtrar (Deixe vazio [] para pegar tudo)
FILTRO_PALAVRAS = [] 
PASTA_IMAGENS = "temp_images"

# Validação da API Key
if not API_KEY:
    print("ERRO CRÍTICO: Crie um arquivo .env com GEMINI_API_KEY=sua_chave")
    exit()

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

console = Console()

# --- CLASSE GERADORA DE PDF ---
class RelatorioPDF(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 16)
        self.cell(0, 10, 'Beyond - Resumo Diário', align='C')
        self.ln(5)
        self.set_font('Helvetica', 'I', 10)
        self.cell(0, 10, f'Gerado em: {datetime.now().strftime("%d/%m/%Y %H:%M")}', align='C')
        self.ln(15)

    def adicionar_topico(self, titulo, texto, url_imagem=None):
        try:
            self.set_font('Helvetica', 'B', 14)
            self.set_fill_color(230, 230, 250)
            # Tratamento básico de caracteres
            titulo_safe = titulo.encode('latin-1', 'replace').decode('latin-1')
            self.cell(0, 8, titulo_safe, fill=True, ln=True)
            self.ln(4)
            
            self.set_font('Helvetica', '', 11)
            texto_safe = texto.encode('latin-1', 'replace').decode('latin-1')
            self.multi_cell(0, 6, texto_safe)
            self.ln(4)

            # Lógica de Imagem
            if url_imagem and "http" in url_imagem:
                if not os.path.exists(PASTA_IMAGENS):
                    os.makedirs(PASTA_IMAGENS)
                
                nome_img = f"{PASTA_IMAGENS}/img_{int(time.time())}_{id(titulo)}.jpg"
                try:
                    # Headers para tentar evitar bloqueio de download da imagem (hotlinking)
                    headers = {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    }
                    response = requests.get(url_imagem, headers=headers, timeout=5)
                    if response.status_code == 200:
                        with open(nome_img, 'wb') as f:
                            f.write(response.content)
                        # Verifica se imagem não está corrompida antes de inserir
                        if os.path.getsize(nome_img) > 0:
                            self.image(nome_img, x=20, w=170)
                            self.ln(5)
                except Exception as e:
                    pass 
        except Exception as e:
            pass
        self.ln(10)

# --- FUNÇÕES DE SCRAPING (VIA CDP) ---
def coletar_tweets_via_cdp(status_panel):
    tweets_coletados = []
    
    with sync_playwright() as p:
        try:
            # Tenta conectar ao Chrome já aberto na porta 9222
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
            
            # Pega o contexto atual (a janela aberta)
            context = browser.contexts[0]
            
            # Tenta achar a aba do Twitter ou pega a primeira ativa
            page = context.pages[0]
            for p_aberta in context.pages:
                if "x.com" in p_aberta.url or "twitter.com" in p_aberta.url:
                    page = p_aberta
                    break
            
            # Garante que estamos na home (mas sem recarregar se já estiver)
            if "home" not in page.url:
                page.goto("https://x.com/home")
                time.sleep(3) # Espera carregar se mudou de url

            # Scroll suave para carregar tweets
            page.evaluate("window.scrollBy(0, 500)")
            time.sleep(1)

            # Coleta
            # Limita o range para ser um teste rápido
            for _ in range(3): 
                elementos = page.query_selector_all('article[data-testid="tweet"]')
                
                for el in elementos:
                    texto = el.inner_text()
                    
                    # Extração de imagem melhorada
                    img_url = None
                    try:
                        # Procura imagens de mídia (ignora avatares e emojis)
                        imgs = el.query_selector_all('img')
                        for img in imgs:
                            src = img.get_attribute('src')
                            if src and "media" in src:
                                img_url = src
                                break
                    except:
                        pass

                    # Evita duplicatas na lista atual
                    if texto and texto not in [t['texto'] for t in tweets_coletados]:
                        tweets_coletados.append({"texto": texto, "img": img_url})
                
                # Scroll Down para pegar mais
                page.keyboard.press("PageDown")
                time.sleep(1.5)

            # IMPORTANTE: Desconectar, NÃO fechar.
            # Close fecha o seu Chrome. Disconnect só solta o script.
            browser.disconnect()

        except Exception as e:
            console.print(f"[bold red]ERRO DE CONEXÃO:[/]\nVerifique se o Chrome foi iniciado com:\n--remote-debugging-port=9222\nErro técnico: {e}")
            return []
            
    return tweets_coletados

# --- FUNÇÕES DE IA ---
def processar_com_ia(lista_tweets):
    if not lista_tweets:
        return []
    
    # Pega os 20 mais recentes para o resumo
    lista_analise = lista_tweets[:20]
    
    # Prepara o prompt
    prompt_text = "Analise estes tweets da minha timeline (formato: Texto | URL Imagem).\n"
    for i, t in enumerate(lista_analise):
        img_str = f" [Imagem: {t['img']}]" if t['img'] else ""
        prompt_text += f"\n--- Tweet {i+1} ---\n{t['texto']}{img_str}"

    prompt = f"""
    {prompt_text}

    INSTRUÇÕES:
    1. Aja como um curador de conteúdo pessoal.
    2. Identifique os 3 a 5 tópicos mais interessantes desta lista.
    3. Ignore tweets que sejam apenas anúncios ou spam.
    4. Para cada tópico, escreva um título criativo e um resumo explicativo.
    5. Se o tweet tiver uma URL de imagem associada no texto acima, inclua ela no campo 'imagem_url'. Se não tiver, use null.

    SAÍDA ESPERADA (JSON Puro):
    [
        {{
            "titulo": "Título do Tópico",
            "resumo": "Explicação detalhada do que se trata...",
            "imagem_url": "url_da_imagem_ou_null"
        }}
    ]
    """
    
    try:
        response = model.generate_content(prompt)
        # Limpeza para garantir que o JSON venha limpo
        texto_limpo = re.sub(r"```json|```", "", response.text).strip()
        dados = json.loads(texto_limpo)
        return dados
    except Exception as e:
        console.print(f"[red]Erro na IA: {e}[/]")
        return []

# --- MAIN ---
def main_loop():
    layout = Layout()
    layout.split_column(Layout(name="header", size=3), Layout(name="body"), Layout(name="footer", size=3))
    
    layout["header"].update(Panel(Align.center("BEYOND - READER (Modo Chrome Connect)", vertical="middle"), style="bold white on blue"))
    layout["footer"].update(Panel(Align.center("Ctrl+C para sair", vertical="middle")))

    with Live(layout, refresh_per_second=4, screen=True):
        while True:
            # FASE 1
            layout["body"].update(Panel("Conectando ao Chrome (Porta 9222)...", title="Scraping"))
            tweets = coletar_tweets_via_cdp(layout)
            
            if not tweets:
                layout["body"].update(Panel("Falha ao conectar no Chrome.\nCertifique-se que ele está aberto com --remote-debugging-port=9222", style="red bold"))
                time.sleep(10)
                continue 

            # FASE 2
            layout["body"].update(Panel(f"Gemini analisando {len(tweets)} tweets...", title="IA Processando"))
            resumo = processar_com_ia(tweets)

            if not resumo:
                layout["body"].update(Panel("A IA não retornou dados válidos ou a timeline estava vazia.", style="yellow"))
                time.sleep(5)
                continue

            # FASE 3
            layout["body"].update(Panel("Gerando PDF...", title="Renderização"))
            pdf = RelatorioPDF()
            pdf.add_page()
            
            for item in resumo:
                # Garante que os dados existam antes de passar
                t = item.get('titulo', 'Sem Título')
                r = item.get('resumo', 'Sem Resumo')
                i = item.get('imagem_url')
                pdf.adicionar_topico(t, r, i)
            
            arquivo = f"Beyond_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            pdf.output(arquivo)
            
            msg = f"[bold green]Sucesso![/]\nPDF Gerado: {arquivo}\n\nAguardando próximo ciclo..."
            layout["body"].update(Panel(Align.center(msg, vertical="middle"), border_style="green"))
            
            # Ciclo de espera (Ex: 5 minutos)
            for i in range(300, 0, -1):
                layout["footer"].update(Panel(f"Próxima leitura em {i}s... (Mantenha o Chrome aberto)", style="dim"))
                time.sleep(1)

if __name__ == "__main__":
    main_loop()
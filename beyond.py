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

ARQUIVO_COOKIES = "twitter_auth.json"
PASTA_IMAGENS = "temp_images"

# Validação da API Key
if not API_KEY:
    print("ERRO CRÍTICO: Crie um arquivo .env com GEMINI_API_KEY=sua_chave")
    exit()

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

console = Console()

# --- FUNÇÃO MANUAL DE CAMUFLAGEM (Substitui o playwright-stealth) ---
def injetar_camuflagem(page):
    """
    Injeta scripts JavaScript para enganar o detector de robôs do Twitter.
    Remove a flag 'navigator.webdriver' que entrega a automação.
    """
    page.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
    """)
    page.add_init_script("""
        Object.defineProperty(navigator, 'languages', {
            get: () => ['pt-BR', 'pt', 'en-US', 'en']
        });
    """)
    page.add_init_script("""
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5]
        });
    """)

# --- CLASSE GERADORA DE PDF ---
class RelatorioPDF(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 16)
        self.cell(0, 10, 'Ghost Reader - Resumo Diário', align='C')
        self.ln(5)
        self.set_font('Helvetica', 'I', 10)
        self.cell(0, 10, f'Gerado em: {datetime.now().strftime("%d/%m/%Y %H:%M")}', align='C')
        self.ln(15)

    def adicionar_topico(self, titulo, texto, url_imagem=None):
        try:
            self.set_font('Helvetica', 'B', 14)
            self.set_fill_color(230, 230, 250)
            titulo_safe = titulo.encode('latin-1', 'replace').decode('latin-1')
            self.cell(0, 8, titulo_safe, fill=True, ln=True)
            self.ln(4)
            
            self.set_font('Helvetica', '', 11)
            texto_safe = texto.encode('latin-1', 'replace').decode('latin-1')
            self.multi_cell(0, 6, texto_safe)
            self.ln(4)

            if url_imagem:
                if not os.path.exists(PASTA_IMAGENS):
                    os.makedirs(PASTA_IMAGENS)
                
                nome_img = f"{PASTA_IMAGENS}/img_{int(time.time())}.jpg"
                try:
                    response = requests.get(url_imagem, timeout=5)
                    if response.status_code == 200:
                        with open(nome_img, 'wb') as f:
                            f.write(response.content)
                        self.image(nome_img, x=20, w=170)
                        self.ln(5)
                except:
                    pass 
        except Exception:
            pass
        self.ln(10)

# --- FUNÇÕES DE SCRAPING ---
def coletar_tweets(status_panel):
    tweets_coletados = []
    
    with sync_playwright() as p:
        # Configuração do Navegador
        # Se existir cookies, tenta headless (escondido). Se não, abre visual.
        usar_headless = os.path.exists(ARQUIVO_COOKIES)
        
        # User Agent Comum (Windows 10 / Chrome)
        user_agent_real = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"

        browser = p.chromium.launch(
            headless=usar_headless,
            args=["--disable-blink-features=AutomationControlled"] # Desativa flag de automação do Chrome
        )
        
        if usar_headless:
            context = browser.new_context(storage_state=ARQUIVO_COOKIES, user_agent=user_agent_real)
        else:
            context = browser.new_context(user_agent=user_agent_real)
            console.print("[yellow]MODO VISUAL ATIVADO: O navegador abrirá para login.[/]")

        page = context.new_page()
        injetar_camuflagem(page) # Aplica a camuflagem manual

        try:
            # Se não for headless, significa que precisamos logar
            if not usar_headless:
                console.print("[bold cyan]>>> AÇÃO MANUAL NECESSÁRIA <<<[/]")
                console.print("1. O navegador vai abrir no site do X/Twitter.")
                console.print("2. Faça seu login manualmente.")
                
                page.goto("https://x.com/i/flow/login", timeout=60000)
                
                # --- O PULO DO GATO ---
                # O script vai PARAR AQUI e esperar você dar ENTER.
                # O navegador NÃO vai fechar enquanto você não apertar Enter.
                input("\n>>> FAÇA O LOGIN NO NAVEGADOR E DEPOIS PRESSIONE [ENTER] AQUI <<<\n")
                
                # Salva o estado logado
                context.storage_state(path=ARQUIVO_COOKIES)
                console.print("[green]Login salvo! Continuando...[/]")
            else:
                # Se já tem cookies, vai direto
                page.goto("https://x.com/home", timeout=60000)

            # Espera a timeline carregar
            try:
                page.wait_for_selector('article[data-testid="tweet"]', timeout=15000)
            except:
                console.print("[red]Timeout: Não consegui ler os tweets. Tente apagar o arquivo .json e logar de novo.[/]")
                return []

            # Coleta
            for _ in range(5): 
                elementos = page.query_selector_all('article[data-testid="tweet"]')
                for el in elementos:
                    texto = el.inner_text()
                    img_tag = el.query_selector('img[src*="media"]')
                    img_url = img_tag.get_attribute('src') if img_tag else None

                    if texto not in [t['texto'] for t in tweets_coletados]:
                        if not FILTRO_PALAVRAS or any(p.lower() in texto.lower() for p in FILTRO_PALAVRAS):
                            tweets_coletados.append({"texto": texto, "img": img_url})
                
                page.keyboard.press("PageDown")
                time.sleep(2)

        except Exception as e:
            console.print(f"[red]Erro no scraping: {e}[/]")
        finally:
            browser.close()
            
    return tweets_coletados

# --- FUNÇÕES DE IA ---
def processar_com_ia(lista_tweets):
    if not lista_tweets:
        return []
    
    # Limita quantidade para não estourar tokens
    lista_analise = lista_tweets[:40]
    texto_bruto = "\n---\n".join([f"Texto: {t['texto']} | Img: {t['img']}" for t in lista_analise])
    
    prompt = f"""
    Você é o 'Ghost Reader'. Analise estes tweets brutos da minha timeline.
    
    1. Agrupe por Tópicos Relevantes.
    2. Crie um Título curto.
    3. Resuma o que está acontecendo.
    4. Selecione a melhor URL de imagem para ilustrar (ou null).

    Retorne APENAS JSON válido:
    [
        {{
            "titulo": "...",
            "resumo": "...",
            "imagem_url": "..."
        }}
    ]

    TWEETS:
    {texto_bruto}
    """
    
    try:
        response = model.generate_content(prompt)
        texto_limpo = re.sub(r"```json|```", "", response.text).strip()
        dados = json.loads(texto_limpo)
        return dados
    except:
        return []

# --- MAIN ---
def main_loop():
    layout = Layout()
    layout.split_column(Layout(name="header", size=3), Layout(name="body"), Layout(name="footer", size=3))
    
    layout["header"].update(Panel(Align.center("GHOST READER", vertical="middle"), style="bold white on purple"))
    layout["footer"].update(Panel(Align.center("Ctrl+C para sair", vertical="middle")))

    with Live(layout, refresh_per_second=4, screen=True):
        while True:
            # FASE 1
            layout["body"].update(Panel("Acessando Twitter...", title="Scraping"))
            tweets = coletar_tweets(layout)
            
            if not tweets:
                layout["body"].update(Panel("Falha na coleta. Verifique o login.", style="red"))
                time.sleep(5)
                continue # Tenta de novo

            # FASE 2
            layout["body"].update(Panel(f"Analisando {len(tweets)} tweets...", title="IA Gemini"))
            resumo = processar_com_ia(tweets)

            # FASE 3
            layout["body"].update(Panel("Gerando PDF...", title="Renderização"))
            pdf = RelatorioPDF()
            pdf.add_page()
            
            for item in resumo:
                pdf.adicionar_topico(item.get('titulo',''), item.get('resumo',''), item.get('imagem_url'))
            
            arquivo = f"GhostReader_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            pdf.output(arquivo)
            
            msg = f"[bold green]Concluído![/]\nArquivo: {arquivo}"
            layout["body"].update(Panel(Align.center(msg, vertical="middle"), border_style="green"))
            
            # Espera 1 minuto antes de buscar de novo
            for i in range(60, 0, -1):
                layout["footer"].update(Panel(f"Próxima leitura em {i}s...", style="dim"))
                time.sleep(1)

if __name__ == "__main__":
    main_loop()
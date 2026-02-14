# Beyond

> "Life is impermanent, do not waste your life in vain."

Ferramenta CLI em Python que se conecta ao seu navegador (Chrome), captura a timeline do Twitter/X, utiliza IA (Google Gemini) para resumir o conteúdo e gera um relatório em PDF.

Diferente de bots tradicionais, o **Beyond** não tenta fazer login ou quebrar CAPTCHAs. Ele utiliza o protocolo CDP para ler o que você já está vendo na sua tela, garantindo maior segurança e estabilidade.

## Instalação

1. **Instale as dependências:**
   ```bash
   pip install playwright google-generativeai fpdf rich python-dotenv requests
Instale os binários do Playwright:

Bash
python -m playwright install
Configuração da API:
Crie um arquivo .env na raiz do projeto com sua chave da API do Google Gemini:

Snippet de código
GEMINI_API_KEY=Sua_Chave_Aqui
Como Usar
O Beyond funciona conectando-se a uma janela do Chrome que já está aberta no seu computador. Siga estes passos:

1. Feche o Chrome
Certifique-se de fechar todas as janelas do Google Chrome abertas.

2. Abra o Chrome no Modo Debug
Abra seu terminal (CMD, PowerShell ou Bash) e execute o comando abaixo para iniciar o Chrome com a porta de depuração aberta:

Windows:

PowerShell
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
macOS:

Bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222
Linux:

Bash
google-chrome --remote-debugging-port=9222
3. Acesse o Twitter/X
Na janela do Chrome que se abriu, acesse https://x.com e certifique-se de estar logado na sua conta. Deixe a aba aberta na sua Timeline.

4. Execute o Beyond
Em outro terminal, na pasta do projeto, rode:

Bash
python beyond.py
O script irá:

Conectar-se à janela do Chrome aberta.

Ler os tweets e baixar as imagens temporariamente.

Enviar os dados para o Gemini (IA).

Gerar o PDF na pasta do projeto.

Funcionamento Técnico
Conexão CDP: Em vez de abrir um novo navegador, o script usa playwright.connect_over_cdp("http://localhost:9222"). Isso permite que o script "enxergue" o que o usuário vê, aproveitando a sessão de login e cookies já existentes, sem disparar detecções de bot.

IA Multimodal: Envia textos e bytes de imagens para o Google Gemini 1.5 Flash. O modelo atua como um curador, agrupando tópicos e ignorando spam.

Renderização: A biblioteca FPDF compila o JSON estruturado pela IA em um arquivo visualmente limpo.
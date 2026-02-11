# beyond
Life is impermanent, do not waste your life in vain.

Ferramenta CLI em Python que acessa o Twitter/X, coleta os tweets da timeline, resume o conteúdo usando IA (Google Gemini) e gera um relatório em PDF.

## Instalação

1. **Instale as dependências:**
   ```bash
   pip install playwright google-generativeai fpdf rich python-dotenv requests

```

2. **Instale os navegadores do Playwright:**
```bash
python -m playwright install

```


3. **Configuração:**
Crie um arquivo `.env` na raiz do projeto com sua chave da API:
```env
GEMINI_API_KEY=Sua_Chave_Aqui

```



## Como Usar

### Primeira Execução (Configuração de Login)

Na primeira vez, o script precisa salvar seus cookies de sessão.

1. Execute o script:
```bash
python beyond.py

```


2. O navegador abrirá automaticamente. **Faça o login manualmente** na sua conta.
3. Assim que a timeline carregar, volte ao terminal e pressione **ENTER**.
4. O arquivo `twitter_auth.json` será criado e o PDF gerado.

### Execuções Seguintes

Apenas rode o script novamente. Ele usará os cookies salvos e rodará em modo oculto (headless), gerando o PDF automaticamente na pasta do projeto.

## Funcionamento Técnico

* **Scraping:** Utiliza `Playwright` com injeção de scripts (stealth) para evitar detecção de bot e manter a sessão ativa.
* **IA:** Envia os textos e URLs de imagens para o `Google Gemini 1.5 Flash`, que agrupa tópicos repetidos e resume o conteúdo.
* **Output:** A biblioteca `FPDF` compila o JSON retornado pela IA em um arquivo PDF com layout de newsletter.

```

```
<div align="center">

# BEYOND

> *"Life is impermanent, do not waste your life in vain."*

![Python](https://img.shields.io/badge/python-3.9+-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Status](https://img.shields.io/badge/status-active-success?style=flat-square)

</div>

---

## 📋 Sobre o Projeto

O **Beyond** é uma ferramenta CLI (Command Line Interface) de automação e curadoria de conteúdo.

O software conecta-se a uma instância ativa do Google Chrome via **CDP (Chrome DevTools Protocol)** para capturar a timeline do usuário no X (Twitter). Diferente de scrapers tradicionais, ele utiliza a sessão autenticada do próprio navegador, garantindo segurança e evitando bloqueios por CAPTCHA. O conteúdo extraído é processado por modelos de IA Generativa para criar resumos executivos em PDF.

---

## ⚙️ Arquitetura Técnica

| Componente | Tecnologia | Função |
| :--- | :--- | :--- |
| **Core** | Python | Orquestração do fluxo e lógica principal. |
| **Conexão** | Playwright (CDP) | Comunicação via WebSocket com o navegador aberto (Porta 9222). |
| **Inteligência** | Google Gemini 1.5 | Análise multimodal (Texto + Imagem) e sumarização. |
| **Renderização** | FPDF | Geração do relatório final em formato PDF. |
| **Interface** | Rich | Formatação visual no terminal (logs e barras de progresso). |

---

## 📦 Instalação

Siga os passos abaixo para configurar o ambiente.

### 1. Instalar Dependências

Instale as bibliotecas necessárias listadas no projeto:

    pip install playwright google-generativeai fpdf rich python-dotenv requests

### 2. Configurar Drivers

Necessário para o funcionamento do motor do Playwright:

    python -m playwright install

### 3. Variáveis de Ambiente

Crie um arquivo chamado `.env` na raiz do projeto contendo sua chave de API do Google Gemini:

    GEMINI_API_KEY=Sua_Chave_Aqui_XYZ

---

## 🚀 Como Usar

O Beyond opera em modo *sidecar*, acoplado ao seu navegador principal.

### Passo 1: Iniciar o Chrome em Modo Debug

Feche todas as instâncias do Chrome abertas no computador. Execute o comando abaixo no seu terminal para abrir o navegador com a porta de depuração habilitada:

**Windows (PowerShell ou CMD)**

    "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222

**Linux**

    google-chrome --remote-debugging-port=9222

**macOS**

    /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222

### Passo 2: Acessar a Plataforma

Na janela do Chrome que se abriu, acesse **x.com** e garanta que você está logado. Mantenha a aba da timeline aberta.

### Passo 3: Executar o Script

Em um novo terminal, dentro da pasta do projeto, execute:

    python beyond.py

---

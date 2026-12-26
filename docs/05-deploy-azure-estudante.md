# Guia de Deploy via Azure Cloud Shell (Azure for Students)

Este guia publica o **Scriptorium** 100% na nuvem usando sua assinatura **Azure for Students** direto pelo **Azure Cloud Shell** no navegador — sem precisar instalar nada no Windows.

---

## Arquitetura Provisionada no Azure

1. **Frontend (React/Vite):** **Azure Static Web Apps (Free)** — gratuito para sempre, HTTPS automático (`https://swa-scriptorium-xxxx.azurestaticapps.net`).
2. **Backend (FastAPI + PyMuPDF + WeasyPrint):** **Azure Container Apps (Consumption)** — cota gratuita mensal permanente + `min-replicas: 0` (hiberna quando ninguém usa).
3. **Banco de Dados (PostgreSQL 16 + `pgvector`):** **Azure Database for PostgreSQL Flexible Server (`Standard_B1ms`, 32 GB)** — elegível ao Free Tier de 12 meses / créditos de estudante, com extensão `VECTOR` habilitada automaticamente.
4. **Arquivos (PDFs/DOCX e Exportações):** **Azure Blob Storage (`Standard_LRS`, container privado `scriptorium-files`)** — mantém os documentos persistentes mesmo quando o container hiberna.
5. **Inteligência Artificial Online (gratuita):** **Google Gemini API (Free Tier)** no Google AI Studio (já integrada na tela **Provedores de IA** do sistema).

---

## Passo 1 — Enviar o projeto para um repositório no GitHub

No seu computador (PowerShell na pasta `c:\Users\lustrabits\Documents\Sistema_Academico`):

```powershell
git init
git add .
git commit -m "Plataforma Scriptorium completa pronta para Azure"
gh repo create scriptorium-academico --private --source=. --push
```

> Se preferir um repositório público ou criar manualmente no github.com, basta fazer `git remote add origin <URL>` e `git push -u origin main`.

---

## Passo 2 — Abrir o Azure Cloud Shell (Bash)

1. Acesse https://portal.azure.com com sua conta **Azure for Students**.
2. Clique no ícone **`>_` (Cloud Shell)** na barra superior direita do portal.
3. Escolha o modo **Bash** (se for a primeira vez, confirme a criação do storage padrão do Cloud Shell).
4. Confira se a assinatura ativa é **Azure for Students**:
   ```bash
   az account show --query "{Nome:name, Estado:state}" -o table
   ```

---

## Passo 3 — Clonar e executar o script de deploy (1 comando)

No terminal **Bash** do Azure Cloud Shell:

```bash
# Se o repositorio for privado, voce pode autenticar com: gh auth login (ou HTTPS com token)
git clone https://github.com/<SEU_USUARIO>/scriptorium-academico.git
cd scriptorium-academico

# Executa o deploy completo (Infra + PostgreSQL/pgvector + Blob Storage + Backend + Frontend)
LOCATION=eastus2 SUFFIX=prof2026 bash infra/azure/deploy-azure-cloudshell.sh
```

> **Sobre a região:** `eastus2` tem ótima disponibilidade na assinatura **Azure for Students** para PostgreSQL Flexible Server `B1ms` e Container Apps. Caso queira tentar no Brasil, use `LOCATION=brazilsouth`.

O script leva cerca de **6 a 8 minutos** (criação do PostgreSQL + build remoto do container Python/WeasyPrint + build e publicação do Frontend) e, ao final, imprime o link HTTPS pronto:

```text
Link do Sistema (envie para o seu pai): https://swa-scriptorium-prof2026.xxxx.azurestaticapps.net
API Backend (Healthcheck):              https://ca-scriptorium-api-prof2026.xxxx.eastus2.azurecontainerapps.io/api/v1/health
```

---

## Passo 4 — Ativar a IA Gratuita na Nuvem para o seu Pai (Google Gemini Free)

Como o Ollama fica no seu computador local, para seu pai usar o Assistente de IA e Fichamentos de qualquer lugar:

1. Acesse https://aistudio.google.com/apikey com uma conta Google e clique em **Create API key** (gratuito).
2. Abra o link do **Scriptorium** publicado no Azure, crie a conta do seu pai e vá em **Provedores de IA** (`/provedores-ia`).
3. Selecione **Google Gemini**:
   - **Modelo principal (Chat):** `gemini-2.0-flash`
   - **Modelo de Embeddings (RAG):** `text-embedding-004`
   - **Chave de API:** cole a chave gerada (fica cifrada com Fernet no banco)
   - Clique em **Salvar provedor** e **Testar conexão**.

---

## Passo 5 — Dica de Economia no Azure for Students

- Em **Portal do Azure → Cost Management → Budgets**, crie um alerta gratuito de orçamento (ex.: aviso em US\$ 5 e US\$ 15).
- O **Container App** escala para `0` réplicas automaticamente quando ocioso (o primeiro acesso após inatividade leva ~5–10s para acordar).
- O **Azure Static Web Apps (Free)** tem custo US\$ 0 permanente.
- Caso queira excluir tudo no futuro para zerar qualquer uso de recursos:
  ```bash
  az group delete --name rg-scriptorium --yes --no-wait
  ```

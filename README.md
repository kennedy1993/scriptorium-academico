# Scriptorium — Plataforma Inteligente de Produção Acadêmica

Plataforma SaaS completa para planejamento, organização, redação estruturada, gestão documental, fichamento inteligente, revisão assistida por IA (com RAG híbrido rastreável e aprovação humana obrigatória), gestão bibliográfica e exportação de trabalhos acadêmicos em **DOCX** e **PDF**.

## Documentação de Arquitetura e Operação

- [01 — Visão do Produto, Arquitetura Técnica e Módulos](docs/01-visao-e-arquitetura.md)
- [02 — Arquitetura do Banco de Dados e Modelo ER (23+ entidades)](docs/02-modelo-dados-er.md)
- [03 — Segurança, Riscos Técnicos, Plano por Fases e Backlog](docs/03-seguranca-riscos-roadmap.md)
- [04 — Guia de Produção, Auditoria de Segurança e Operação](docs/04-guia-producao-e-auditoria.md)
- [05 — Guia de Deploy no Microsoft Azure (Azure for Students)](docs/05-deploy-azure-estudante.md)

## Stack Tecnológica

- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0 (Async), Alembic, PostgreSQL 16 + `pgvector`, PyMuPDF, `python-docx`, WeasyPrint, Pytest, Uvicorn.
- **Frontend:** React 18, TypeScript, Vite (com code-splitting), Tailwind CSS, shadcn/ui, React Router, TanStack Query, React Hook Form, Zod, Tiptap.
- **IA & RAG:** Camada independente compatível com **OpenAI**, **Anthropic Claude**, **Google Gemini**, **Ollama (local)** e **APIs compatíveis com OpenAI**, com busca híbrida (`pgvector` HNSW + PostgreSQL Full-Text Search `tsvector` + RRF) isolada por projeto.
- **Segurança:** Argon2id, JWT Access Token (15 min) + Refresh Token rotacionado em cookie `HttpOnly` com detecção de reuso, cifragem Fernet para chaves de IA, validação binária de uploads (*magic bytes* + anti-zip-bomb), rate limiting, sanitização contra XSS e trilha de auditoria (`AuditLog`).

## Todos os 10 Módulos Implementados

1. **Autenticação e Usuários:** Cadastro, login, refresh rotacionado, logout/logout-all, perfil acadêmico, recuperação/alteração de senha e gestão de sessões ativas.
2. **Dashboard Real:** Métricas reais do PostgreSQL (projetos, palavras redigidas, documentos, fichamentos, referências), barras de progresso, conclusão rápida de tarefas e feed de atividades.
3. **Gerenciamento de Projetos Acadêmicos:** Metadados completos, objetivos geral/específicos, metodologia + registro nominal de decisões metodológicas, tarefas/prazos e configurações isoladas.
4. **Documento Mestre:** Árvore hierárquica configurável e reordenável, editor rico **Tiptap** com autosave, painel de notas/argumentos (`ResearchNote`) e histórico imutável de versões (`SectionVersion`) com comparador de **diff** e restauração segura.
5. **Biblioteca Acadêmica:** Upload seguro PDF/DOCX, deduplicação SHA-256, extração preservando numeração de páginas, metadados com selo de conferência (`UNVERIFIED` / `VERIFIED_USER`), visualizador inline de PDF, download autenticado e adaptadores preparados para Crossref/OpenAlex.
6. **Fichamentos Inteligentes:** Todos os 14 campos obrigatórios, citações diretas ancoradas à página, citações indiretas, pré-preenchimento assistido por IA (Modo 5) com filtro anti-alucinação de páginas, aprovação humana e sínteses comparativas (`LiteratureReview`).
7. **Assistente de IA Contextual (7 Modos + RAG):** Orientador de Pesquisa, Revisor Acadêmico, Analista de Literatura, Assistente Metodológico, Assistente de Fichamentos, Assistente de Referências e Revisor de Estrutura — respostas em 4 blocos (Fatos, Interpretações, Sugestões, Limitações), fontes recuperadas clicáveis, aprovação humana obrigatória gerando `SectionVersion` e registro de transparência (`AIInteractionLog`).
8. **Estruturação da Pesquisa:** Orientações configuráveis por seção (Introdução, Referencial Teórico, Método, Análise de Resultados, Discussão e Conclusão).
9. **Referências e Formatação:** Estilos configuráveis **ABNT**, **APA**, **IEEE** e **Vancouver**, vinculação de citações às seções, auditoria de referências não utilizadas/não validadas/campos obrigatórios e exportação **BibTeX (`.bib`)**.
10. **Exportação de Documentos:** Modelos configuráveis para **DOCX** e **PDF** com capa, folha de rosto, sumário, hierarquia de títulos, numeração de páginas, tabelas, citações, referências e anexo opcional de transparência do uso de IA.

## Como Executar (Desenvolvimento)

```powershell
# Subir toda a stack (PostgreSQL + pgvector, Backend FastAPI e Frontend Vite)
docker compose up -d --build
```

- **Frontend:** http://localhost:5173
- **API Backend:** http://localhost:8020
- **Documentação OpenAPI (Swagger):** http://localhost:8020/docs
- **PostgreSQL + pgvector:** `localhost:5440`

### Usando Ollama Local (Opcional)

Em **Provedores de IA** (`/provedores-ia`), selecione **Ollama (Local)** com Base URL `http://host.docker.internal:11434`, informe o modelo instalado (ex.: `llama3.1`) e o modelo de embeddings (ex.: `nomic-embed-text`) e clique em **Testar conexão**.

## Como Executar Testes e Validações

```powershell
# Suíte completa de testes automatizados (unitários, integração e segurança)
docker compose exec backend pytest -v

# Verificação de qualidade e estilo do backend
docker compose exec backend ruff check app tests

# Checagem TypeScript e build de produção do frontend
Set-Location frontend; npm run build
```

## Status das Fases

- [x] **Fase 1** — Planejamento e Arquitetura
- [x] **Fase 2** — Fundação do Sistema e Autenticação
- [x] **Fase 3** — Gerenciamento Acadêmico (Dashboard, Projetos, Documento Mestre)
- [x] **Fase 4** — Biblioteca Acadêmica e Fichamentos
- [x] **Fase 5** — Inteligência Artificial e RAG
- [x] **Fase 6** — Referências, Formatação e Exportação (DOCX/PDF)
- [x] **Fase 7** — Testes Abrangentes, Segurança, Otimização e Produção

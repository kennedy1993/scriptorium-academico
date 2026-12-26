# Documento de Visão, Arquitetura Técnica e Módulos

> **Projeto:** Scriptorium — Plataforma Inteligente de Produção Acadêmica (codinome configurável)
> **Versão:** 1.0 (Fase 1 — Planejamento e Arquitetura)
> **Status:** Aguardando aprovação para início da implementação

---

## 1. Documento de Visão do Produto

### 1.1 Propósito e Posicionamento

O **Scriptorium** é uma plataforma web SaaS voltada ao apoio rigoroso de todo o ciclo de produção acadêmica e científica — desde a concepção do tema, delimitação do problema e levantamento bibliográfico até a redação estruturada do manuscrito, revisão metodológica, gestão de referências e exportação formatada.

Diferentemente de geradores automáticos de texto, o produto adota a filosofia **Human-in-the-Loop & Evidence-First**: o pesquisador mantém 100% da autoria intelectual, das decisões metodológicas e do controle editorial, enquanto a inteligência artificial atua como copiloto analítico, revisor crítico e assistente de leitura estritamente ancorado nas fontes fornecidas pelo próprio pesquisador.

### 1.2 Público-Alvo e Tipos de Trabalho

- **Público-alvo:** Graduandos (TCC), mestrandos, doutorandos, pesquisadores independentes, professores-pesquisadores e equipes de P&D.
- **Tipos de documentos suportados (com templates estruturais configuráveis):**
  - Trabalhos acadêmicos e ensaios científicos
  - Projetos e pré-projetos de pesquisa
  - Artigos científicos (periódicos e congressos)
  - Trabalhos de Conclusão de Curso (TCC)
  - Dissertações de mestrado
  - Teses de doutorado
  - Relatórios técnicos e científicos

### 1.3 Tradução dos 10 Princípios Fundamentais em Garantias Arquiteturais

| # | Princípio Fundamental | Garantia Técnica na Plataforma |
|---|---|---|
| 1 | Toda afirmação relevante deve ter fundamentação verificável | Respostas RAG retornam citações vinculadas a `document_id`, `chunk_id` e `page_number`. |
| 2 | IA nunca inventa autores, DOI, ISBN, dados ou referências | Prompts de sistema restritivos + validação contra metadados do projeto; geração de referência sem fonte é bloqueada e marcada como `UNVERIFIED`. |
| 3 | Informar limitações quando não houver evidências | Schema estruturado da resposta da IA inclui campo obrigatório `limitations` e fallback explícito quando a recuperação vetorial não atinge o limiar de relevância. |
| 4 | Diferenciar fatos das fontes, interpretações e sugestões | Contrato JSON estruturado nas respostas da IA: `facts_from_sources`, `interpretations`, `suggestions` e `limitations`, renderizados visualmente separados na UI. |
| 5 | Revisão e aprovação humana obrigatória | A IA nunca escreve diretamente em `ProjectSection`; gera propostas vinculadas a `AIInteractionLog` que passam por fluxo explícito `Revisar -> Editar/Aprovar/Rejeitar` antes de gerar nova `SectionVersion`. |
| 6 | Preservar histórico de alterações e versões | Toda edição relevante ou aprovação de conteúdo cria snapshots imutáveis em `SectionVersion` e registros em `AuditLog`. |
| 7 | Decisões metodológicas registradas pelo pesquisador | Entidade dedicada `ResearchMethodology` com registro nominal de decisões, justificativas e histórico, vedando invenção de procedimentos pela IA. |
| 8 | Estruturas acadêmicas configuráveis | Templates e orientações por seção são dados configuráveis (`ProjectSettings` + `ProjectSection`), adaptáveis a normas institucionais e do orientador. |
| 9 | Registro transparente do uso de IA | Tabela `AIInteractionLog` audita modelo, provedor, modo, prompt/resposta, contexto utilizado e decisão humana (aprovado/editado/rejeitado), exportável como relatório de transparência. |
| 10 | Privacidade e segurança como requisito de base | Segregação estrita por `user_id` e `project_id` em banco, storage e busca vetorial; chaves cifradas; zero uso de dados dos projetos para treinamento externo por padrão. |

---

## 2. Arquitetura Técnica

### 2.1 Estilo Arquitetural

Adotaremos um **Monólito Modular (Modular Monolith)** com **Arquitetura em Camadas Estritas** no backend e uma **SPA (Single Page Application)** moderna orientada a *feature slices* no frontend.

**Justificativa:** Para um produto SaaS acadêmico de alta coesão de domínio (projetos, documento mestre, biblioteca, fichamentos, referências e RAG compartilham forte integridade relacional), um monólito modular entrega transações ACID nativas em PostgreSQL, baixa latência, simplicidade de deploy e testes integrados confiáveis, mantendo fronteiras limpas que permitem desacoplar workers pesados (extração de PDF, geração de embeddings e exportação PDF/DOCX) quando a escala exigir.

### 2.2 Camadas do Backend (Python 3.12 + FastAPI + SQLAlchemy 2.0)

1. **API / Routes (`app/api/v1/endpoints/`)**: Responsável exclusivamente por roteamento HTTP, parsing de parâmetros, injeção de dependências (`Depends`), status codes e serialização via Pydantic v2. Zero regra de negócio ou queries SQL diretas.
2. **Schemas (`app/schemas/`)**: Contratos Pydantic v2 explícitos separados por intenção (`*Create`, `*Update`, `*Response`, `*Summary`, `PaginatedResponse[T]`).
3. **Dependencies (`app/api/deps.py`)**: Resolução de sessão de banco, autenticação JWT, verificação de autorização por recurso (`get_authorized_project`) e rate limiters.
4. **Services (`app/services/`)**: Orquestração de casos de uso, regras de negócio, validação de permissões, fronteiras transacionais (`commit`/`rollback`) e disparo de auditoria (`AuditLog`).
5. **Repositories (`app/repositories/`)**: Encapsulamento exclusivo de acesso a dados com **SQLAlchemy 2.0** (`select()`, `insert()`, `update()`, eager loading explícito com `selectinload`/`joinedload`, paginação padronizada e filtro automático de `deleted_at IS NULL`).
6. **Models (`app/models/`)**: Mapeamento Declarativo SQLAlchemy 2.0 com tipagem moderna (`Mapped[...]`, `mapped_column(...)`), mixins reutilizáveis (`UUIDPrimaryKeyMixin`, `TimestampMixin`, `SoftDeleteMixin`).
7. **AI Layer (`app/ai/`)**:
   - `providers/`: Interface abstrata (`LLMProvider` / `EmbeddingProvider`) com implementações intercambiáveis para **OpenAI**, **Anthropic Claude**, **Google Gemini**, **Ollama** e **OpenAI-Compatible APIs**.
   - `prompts/`: Templates versionados e parametrizados para cada um dos 7 modos do assistente, impondo rigor acadêmico e formato estruturado.
   - `rag/`: Pipeline de chunking com preservação de páginas, geração de embeddings, busca híbrida (`pgvector` HNSW + PostgreSQL Full-Text Search `tsvector` + Reciprocal Rank Fusion) e montagem de contexto com citações rastreáveis.
8. **Document Processing (`app/document_processing/`)**:
   - Extratores (`pdf_extractor.py`, `docx_extractor.py`) com preservação de paginação e metadados.
   - Detecção de duplicidades (SHA-256 + DOI + normalização de título).
   - Formatadores bibliográficos configuráveis (ABNT, APA, IEEE, Vancouver).
   - Exportadores (`docx_exporter.py`, `pdf_exporter.py`) respeitando hierarquia do Documento Mestre e modelos institucionais.
9. **Core (`app/core/`)**: Configurações tipadas (`pydantic-settings`), criptografia, segurança (Argon2id + JWT), logging estruturado JSON com mascaramento de dados sensíveis, tratamento centralizado de exceções de domínio e rate limiting.

### 2.3 Arquitetura do Frontend (React + TypeScript + Vite)

- **UI & Design System:** Tailwind CSS + shadcn/ui (Radix UI acessível), estética limpa inspirada em Notion e Linear, idioma 100% Português Brasileiro (pt-BR).
- **Estado de Servidor:** TanStack Query v5 para cache, invalidação reativa, estados de loading/erro e atualizações otimistas controladas.
- **Formulários e Validação:** React Hook Form + Zod com esquemas espelhando os contratos do backend.
- **Editor Acadêmico:** Tiptap (ProseMirror) com autosave com debounce + indicador visual de status (`Salvo`, `Salvando...`, `Alterações pendentes`), organização hierárquica de títulos, extensão customizada de citação inline vinculada a `AcademicReference`, painel lateral de orientações da seção e drawer de histórico de versões com diff.
- **Comunicação em Tempo Real (IA):** Server-Sent Events (SSE) para streaming das respostas do assistente mantendo payloads finais estruturados.

### 2.4 Decisões Tecnológicas e Trade-offs

| Decisão | Escolha Recomendada | Vantagens | Desvantagens / Mitigação |
|---|---|---|---|
| **Driver & Sessão SQLAlchemy 2.0** | `AsyncSession` com `psycopg` v3 (async) | Alta concorrência nativa com FastAPI async e streaming de chamadas LLM (`httpx.AsyncClient`). | Exige atenção a lazy loading (`MissingGreenlet`). Mitigação: sempre usar `selectinload`/`joinedload` explícito nos repositórios e `expire_on_commit=False`. |
| **Banco Vetorial para RAG** | PostgreSQL 16 + extensão `pgvector` | Isolamento ACID de permissões (`WHERE user_id = ... AND project_id = ...`), busca híbrida SQL + vetorial sem infraestrutura extra. | Em escalas de dezenas de milhões de chunks exige tuning de índice HNSW. Mitigação: índice HNSW por partição/projeto e abstração `VectorStore` para migração futura se necessário. |
| **Autenticação e Sessão** | JWT Access Token curto (15 min) + Refresh Token rotacionado em cookie `HttpOnly` persistido em `user_sessions` + Hash **Argon2id** | Proteção contra XSS (refresh fora do `localStorage`), revogação imediata de sessões e resistência superior a ataques de força bruta. | Requer CORS configurado com `allow_credentials=True` e rotação atômica. Mitigação: implementação centralizada em `AuthService`. |
| **Persistência do Editor Tiptap** | Dupla representação: `content_json` (ProseMirror JSON) + `content_text` (texto/Markdown derivado) | Preserva citações estruturadas, tabelas, legendas e hierarquia sem perda na exportação DOCX/PDF, enquanto facilita diff, busca e RAG. | Pequeno overhead de sincronização ao salvar. Mitigação: derivação determinística no service ao persistir. |
| **Exportação de PDF** | `WeasyPrint` (HTML + CSS Paged Media `@page`) via container Docker Linux | Controle preciso de margens ABNT, numeração de página, sumário, cabeçalhos e tipografia acadêmica usando CSS padrão. | Dependências nativas (Pango/Cairo) são trabalhosas no Windows nativo. Mitigação: execução padronizada em Docker (`python:3.12-slim`) e interface `PDFExporter` plugável. |
| **Processamento de Arquivos e Embeddings** | Pipeline assíncrono desacoplado com estado persistido no banco (`PENDING -> PROCESSING -> READY/FAILED`) | Não bloqueia requisições HTTP de upload; permite retry idempotente. | Na Fase 4 inicia via `BackgroundTasks`/worker leve em processo; pronto para migrar para `ARQ/Celery + Redis` sem alterar serviços. |
| **Padronização de Runtime** | Docker Compose com `python:3.12-slim`, `node:22-alpine` e `pgvector/pgvector:pg16` | Elimina divergências de ambiente (máquina local tem Python 3.13.8 e Node 26.13.1), garantindo estabilidade de wheels e bibliotecas C. | Requer Docker Desktop ativo para stack completa (mantendo compatibilidade local com venv para testes rápidos). |

---

## 3. Diagramas da Arquitetura

### 3.1 Arquitetura Geral da Plataforma

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (React + TypeScript + Vite)"]
        UI["UI Layer (Tailwind CSS + shadcn/ui)"]
        Editor["Editor Academico (Tiptap / ProseMirror)"]
        State["Estado & Cache (TanStack Query + RHF + Zod)"]
        UI --- Editor
        UI --- State
    end

    subgraph Edge["Camada HTTP & Seguranca (FastAPI)"]
        MW["Middlewares (CORS, Rate Limit, Request ID, Logging Seguro)"]
        AuthDep["Auth & Authorization Deps (JWT + Project Ownership)"]
        Routes["API v1 Routers (REST JSON + SSE Streaming)"]
        MW --> AuthDep --> Routes
    end

    subgraph Domain["Camada de Servicos de Dominio"]
        SAuth["Auth & User Service"]
        SProj["Project & Dashboard Service"]
        SDocM["Master Document & Versioning Service"]
        SLib["Library & Notes (Fichamentos) Service"]
        SRef["References & Citation Service"]
        SExp["Export Service (DOCX / PDF)"]
        SAI["AI Orchestrator Service"]
    end

    subgraph AI["Camada de Inteligencia Artificial & RAG"]
        Prompts["Prompt Registry (7 Modos + Regras Anti-Alucinacao)"]
        RAG["Hybrid RAG Retriever (pgvector HNSW + FTS tsvector)"]
        Providers["LLM & Embedding Provider Abstraction"]
        P1["OpenAI"]
        P2["Anthropic Claude"]
        P3["Google Gemini"]
        P4["Ollama Local"]
        P5["OpenAI-Compatible"]
        Providers --> P1
        Providers --> P2
        Providers --> P3
        Providers --> P4
        Providers --> P5
    end

    subgraph DocProc["Processamento de Documentos"]
        Ext["Extrator PDF / DOCX (Paginacao + Metadados + SHA-256)"]
        Chunk["Chunker Semantico com Localizacao de Pagina"]
        Fmt["Motor de Estilos Bibliograficos (ABNT/APA/IEEE/Vancouver)"]
        ExpEng["Geradores DOCX (python-docx) e PDF (WeasyPrint)"]
    end

    subgraph Data["Persistencia & Infraestrutura"]
        Repo["Repositories (SQLAlchemy 2.0 Async)"]
        DB[("PostgreSQL 16 + pgvector")]
        Storage[("Object / File Storage (Local Volume / S3)")]
        ExtAPI["Integracoes Futuras (Crossref / OpenAlex)"]
    end

    State -->|"HTTPS REST / SSE"| MW
    Routes --> SAuth
    Routes --> SProj
    Routes --> SDocM
    Routes --> SLib
    Routes --> SRef
    Routes --> SExp
    Routes --> SAI

    SAI --> Prompts
    SAI --> RAG
    SAI --> Providers

    SLib --> Ext --> Chunk --> Providers
    SRef --> Fmt
    SExp --> Fmt
    SExp --> ExpEng

    SAuth --> Repo
    SProj --> Repo
    SDocM --> Repo
    SLib --> Repo
    SRef --> Repo
    SExp --> Repo
    SAI --> Repo
    RAG --> Repo

    Repo --> DB
    SLib --> Storage
    SExp --> Storage
    SRef -.->|"Arquitetura preparada"| ExtAPI
```

### 3.2 Fluxo de IA com RAG, Rastreabilidade e Aprovação Humana

```mermaid
sequenceDiagram
    actor Pesquisador
    participant UI as Frontend (Tiptap + AI Panel)
    participant API as FastAPI (AI Endpoint)
    participant Orch as AI Orchestrator
    participant RAG as Hybrid Retriever (pgvector)
    participant LLM as LLM Provider (Configuravel)
    participant DB as PostgreSQL

    Pesquisador->>UI: Solicita apoio (Modo 1..7) em uma secao
    UI->>API: POST /projects/{id}/ai/conversations/{cid}/messages
    API->>Orch: Valida ownership (user_id + project_id)
    Orch->>DB: Carrega projeto, secao, fichamentos e metodologia
    Orch->>RAG: Busca semantica + lexical filtrada por project_id
    RAG->>DB: Query pgvector + tsvector (somente docs do projeto)
    DB-->>RAG: Top-K chunks com document_id e page_number
    RAG-->>Orch: Contexto delimitado com metadados reais
    Orch->>LLM: Prompt do Modo + Regras Anti-Alucinacao + Chunks
    LLM-->>Orch: Resposta estruturada (Fatos / Interpretacoes / Sugestoes / Limitacoes)
    Orch->>DB: Salva AIMessage + AIInteractionLog (status=PENDING)
    Orch-->>UI: Retorna resposta com fontes clicaveis (Doc + Pagina)
    Pesquisador->>UI: Revisa, edita opcionalmente e clica Aprovar ou Rejeitar
    alt Aprovado pelo Pesquisador
        UI->>API: POST /ai/interactions/{log_id}/decision (APPROVED)
        API->>DB: Atualiza ProjectSection + cria SectionVersion + atualiza AIInteractionLog + AuditLog
        API-->>UI: Secao atualizada com nova versao registrada
    else Rejeitado
        UI->>API: POST /ai/interactions/{log_id}/decision (REJECTED)
        API->>DB: Registra rejeicao em AIInteractionLog (manuscrito intacto)
    end
```

---

## 4. Estrutura Completa de Diretórios

A estrutura abaixo segue a organização definida no requisito e incorpora pastas complementares justificadas pela arquitetura modular (`core/exceptions`, `ai/schemas`, `document_processing/exporters` e `frontend/src/features` por domínio).

```text
Sistema_Academico/
├── docs/
│   ├── 01-visao-e-arquitetura.md
│   ├── 02-modelo-dados-er.md
│   └── 03-seguranca-riscos-roadmap.md
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── endpoints/
│   │   │           ├── auth.py
│   │   │           ├── users.py
│   │   │           ├── dashboard.py
│   │   │           ├── projects.py
│   │   │           ├── sections.py
│   │   │           ├── notes.py
│   │   │           ├── methodology.py
│   │   │           ├── objectives.py
│   │   │           ├── tasks.py
│   │   │           ├── documents.py
│   │   │           ├── literature_notes.py
│   │   │           ├── literature_reviews.py
│   │   │           ├── references.py
│   │   │           ├── citations.py
│   │   │           ├── ai_providers.py
│   │   │           ├── ai_assistant.py
│   │   │           ├── exports.py
│   │   │           └── audit.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── encryption.py
│   │   │   ├── exceptions.py
│   │   │   ├── logging.py
│   │   │   ├── rate_limit.py
│   │   │   └── storage.py
│   │   ├── db/
│   │   │   ├── base.py
│   │   │   ├── mixins.py
│   │   │   └── session.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   ├── section.py
│   │   │   ├── research.py
│   │   │   ├── document.py
│   │   │   ├── reference.py
│   │   │   ├── literature.py
│   │   │   ├── ai.py
│   │   │   ├── export.py
│   │   │   └── audit.py
│   │   ├── schemas/
│   │   │   ├── common.py
│   │   │   ├── auth.py
│   │   │   ├── user.py
│   │   │   ├── dashboard.py
│   │   │   ├── project.py
│   │   │   ├── section.py
│   │   │   ├── research.py
│   │   │   ├── document.py
│   │   │   ├── literature.py
│   │   │   ├── reference.py
│   │   │   ├── ai.py
│   │   │   └── export.py
│   │   ├── repositories/
│   │   │   ├── base.py
│   │   │   ├── user_repository.py
│   │   │   ├── project_repository.py
│   │   │   ├── section_repository.py
│   │   │   ├── research_repository.py
│   │   │   ├── document_repository.py
│   │   │   ├── literature_repository.py
│   │   │   ├── reference_repository.py
│   │   │   ├── ai_repository.py
│   │   │   ├── export_repository.py
│   │   │   └── audit_repository.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── user_service.py
│   │   │   ├── dashboard_service.py
│   │   │   ├── project_service.py
│   │   │   ├── section_service.py
│   │   │   ├── research_service.py
│   │   │   ├── document_service.py
│   │   │   ├── literature_service.py
│   │   │   ├── reference_service.py
│   │   │   ├── ai_service.py
│   │   │   ├── export_service.py
│   │   │   └── audit_service.py
│   │   ├── ai/
│   │   │   ├── base.py
│   │   │   ├── factory.py
│   │   │   ├── schemas.py
│   │   │   ├── providers/
│   │   │   │   ├── openai_provider.py
│   │   │   │   ├── anthropic_provider.py
│   │   │   │   ├── gemini_provider.py
│   │   │   │   ├── ollama_provider.py
│   │   │   │   └── openai_compat_provider.py
│   │   │   ├── prompts/
│   │   │   │   ├── base_rules.py
│   │   │   │   └── modes.py
│   │   │   └── rag/
│   │   │       ├── chunker.py
│   │   │       ├── embeddings.py
│   │   │       ├── retriever.py
│   │   │       └── context_builder.py
│   │   ├── document_processing/
│   │   │   ├── extractors/
│   │   │   │   ├── base.py
│   │   │   │   ├── pdf_extractor.py
│   │   │   │   └── docx_extractor.py
│   │   │   ├── deduplication.py
│   │   │   ├── external_sources/
│   │   │   │   ├── base.py
│   │   │   │   ├── crossref_adapter.py
│   │   │   │   └── openalex_adapter.py
│   │   │   ├── citation_styles/
│   │   │   │   ├── base.py
│   │   │   │   ├── abnt.py
│   │   │   │   ├── apa.py
│   │   │   │   ├── ieee.py
│   │   │   │   └── vancouver.py
│   │   │   └── exporters/
│   │   │       ├── docx_exporter.py
│   │   │       └── pdf_exporter.py
│   │   ├── utils/
│   │   │   ├── text.py
│   │   │   ├── hashing.py
│   │   │   └── datetime.py
│   │   └── main.py
│   ├── migrations/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── unit/
│   │   ├── integration/
│   │   └── security/
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/               # Componentes shadcn/ui
│   │   │   └── common/           # EmptyState, LoadingState, ConfirmDialog, etc.
│   │   ├── layouts/
│   │   │   ├── AuthLayout.tsx
│   │   │   ├── AppLayout.tsx
│   │   │   └── ProjectWorkspaceLayout.tsx
│   │   ├── pages/
│   │   │   ├── auth/
│   │   │   ├── dashboard/
│   │   │   └── project/
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── dashboard/
│   │   │   ├── projects/
│   │   │   ├── master-document/  # Editor Tiptap, arvore de secoes, diff de versoes
│   │   │   ├── library/          # Upload, visualizador PDF, metadados
│   │   │   ├── literature-notes/ # Fichamentos inteligentes
│   │   │   ├── references/       # Gerenciador bibliografico e citacoes
│   │   │   ├── ai-assistant/     # Chat contextual, seletor de 7 modos, revisao/aprovacao
│   │   │   ├── methodology/      # Decisoes metodologicas e objetivos
│   │   │   └── exports/          # Configuracao de modelo e download DOCX/PDF
│   │   ├── hooks/
│   │   ├── services/             # Cliente HTTP axios/fetch com interceptor de refresh
│   │   ├── contexts/             # AuthContext, ThemeContext
│   │   ├── routes/               # React Router + ProtectedRoute
│   │   ├── schemas/              # Schemas Zod compartilhados
│   │   ├── types/
│   │   ├── lib/                  # utils.ts, queryClient.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── vite.config.ts
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## 5. Descrição Detalhada dos Módulos Funcionais

### Módulo 1 — Autenticação e Usuários
- **Escopo:** Cadastro, login, logout (com revogação da sessão atual ou de todas as sessões), recuperação de senha por token temporário com hash, gestão de perfil acadêmico (`UserProfile`: instituição, titulação, ORCID, área de atuação), alteração de senha e controle de acesso por usuário/projeto.
- **Endpoints principais:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password`, `GET/PATCH /api/v1/users/me`, `POST /api/v1/users/me/change-password`.

### Módulo 2 — Dashboard
- **Escopo:** Painel analítico real alimentado por agregações SQLAlchemy sobre o PostgreSQL do usuário autenticado: total de projetos, em andamento, concluídos, total de documentos armazenados, fichamentos realizados, referências cadastradas, progresso percentual por projeto (baseado em seções e tarefas), feed de atividades recentes (`AuditLog`) e lista de prazos/tarefas pendentes (`ResearchTask`).
- **Endpoints principais:** `GET /api/v1/dashboard/summary`, `GET /api/v1/dashboard/activities`, `GET /api/v1/dashboard/upcoming-tasks`.

### Módulo 3 — Gerenciamento de Projetos Acadêmicos
- **Escopo:** CRUD completo de `AcademicProject` com todos os campos acadêmicos (título, tema, área do conhecimento, tipo de trabalho, instituição, curso, orientador, problema, pergunta de pesquisa, objetivo geral, objetivos específicos em `ResearchObjective`, justificativa, metodologia em `ResearchMethodology`, data de início, prazo e status) e configurações isoladas (`ProjectSettings`: norma bibliográfica padrão, template estrutural, provedor de IA preferencial, metas de palavras).
- **Automação inicial:** Ao criar um projeto, o serviço instancia automaticamente a árvore padrão de seções do Documento Mestre conforme o tipo de trabalho escolhido (editável pelo pesquisador).

### Módulo 4 — Documento Mestre
- **Escopo:** Núcleo de escrita acadêmica. Estrutura hierárquica configurável de seções (`Introdução`, `Referencial Teórico`, `Método`, `Análise de Resultados`, `Discussão`, `Conclusão`, `Referências`, com suporte a subseções ilimitadas, reordenação via drag-and-drop e adição/remoção de seções).
- **Recursos por seção:**
  - Editor rico Tiptap com autosave debounced, contagem de palavras, inserção estruturada de citações e marcadores.
  - Painel lateral integrado para `ResearchNote` (ideias, anotações, argumentos, trechos de fontes, relações entre autores e decisões de pesquisa).
  - Ciclo de maturidade da seção (`IDEATION`, `DRAFT`, `IN_REVIEW`, `REVISED`, `FINAL`).
  - Histórico imutável de versões (`SectionVersion`) com comparação textual (diff) e restauração segura (gerando nova versão, nunca apagando histórico).

### Módulo 5 — Biblioteca Acadêmica
- **Escopo:** Upload de PDF e DOCX com validação rigorosa, armazenamento isolado por projeto, classificação por categorias/tags, pesquisa por título/autor/palavras-chave, extração automática de texto página a página, extração inicial de metadados (`DocumentMetadata` sempre iniciando como `UNVERIFIED` até conferência), visualização inline de PDF no navegador, detecção de duplicidades via SHA-256 + DOI/título e download autenticado do arquivo original.
- **Extensibilidade:** Interfaces `ExternalMetadataSource` prontas para adaptadores Crossref e OpenAlex.

### Módulo 6 — Fichamentos Inteligentes
- **Escopo:** Criação manual ou assistida por IA de `LiteratureNote` vinculada a um documento e/ou referência.
- **Estrutura obrigatória:** Referência bibliográfica, objetivo do estudo, problema de pesquisa, fundamentação teórica, metodologia, principais resultados, contribuições, limitações, conceitos importantes, citações diretas (lista estruturada `{quote, page_number, chunk_id}`), citações indiretas, página de origem, observações do pesquisador e palavras-chave.
- **Integridade:** A IA só extrai trechos presentes nos chunks do documento selecionado, preservando a página exata extraída do PDF; se a página não for identificável (ex.: DOCX sem quebra fixa), informa explicitamente `page_number: null`. Todo fichamento assistido nasce como `DRAFT_AI` e exige revisão e aprovação do pesquisador.

### Módulo 7 — Assistente de Inteligência Artificial (7 Modos + RAG)
- **Escopo:** Assistente contextual por projeto com recuperação vetorial/lexical (`pgvector` + FTS) sobre documentos, fichamentos, Documento Mestre, referências, metodologia e histórico da conversa.
- **7 Modos Especializados:**
  1. `RESEARCH_ADVISOR` — Orientador de Pesquisa
  2. `ACADEMIC_REVIEWER` — Revisor Acadêmico
  3. `LITERATURE_ANALYST` — Analista de Literatura
  4. `METHODOLOGY_ASSISTANT` — Assistente Metodológico
  5. `READING_NOTE_ASSISTANT` — Assistente de Fichamentos
  6. `REFERENCE_ASSISTANT` — Assistente de Referências
  7. `STRUCTURE_REVIEWER` — Revisor de Estrutura
- **Transparência e Governança:** Toda resposta diferencia visualmente **Fatos extraídos das fontes**, **Interpretações**, **Sugestões** e **Limitações**, exibe cartões clicáveis das fontes recuperadas (documento + página), registra tudo em `AIInteractionLog` e oferece botão explícito **Revisar e Incorporar à Seção** ou **Rejeitar**.

### Módulo 8 — Estruturação da Pesquisa (Orientações Configuráveis)
- **Escopo:** Guia pedagógico interativo embutido no Documento Mestre para cada uma das 6 seções textuais (Introdução, Referencial Teórico, Método, Análise de Resultados, Discussão, Conclusão), exibindo checklist configurável de subelementos (ex.: na Introdução: tema, panorama, lacuna, pergunta, objetivos, justificativa, contexto).
- **Flexibilidade:** O pesquisador pode ativar, desativar, editar ou criar novos itens de orientação por projeto ou tipo de trabalho (nunca trava a escrita).

### Módulo 9 — Referências e Formatação
- **Escopo:** Cadastro manual, importação de metadados (a partir de documentos, BibTeX/RIS e futuramente Crossref/OpenAlex), associação a projetos e fichamentos, inserção de citações no Documento Mestre (`Citation`), geração automática da lista de referências, validação de campos obrigatórios por tipo de obra, detecção automática de **referências cadastradas mas não citadas** e **citações órfãs**, e exportação bibliográfica (BibTeX/RIS/TXT).
- **Normas configuráveis:** Motor plugável com perfis configuráveis para **ABNT**, **APA**, **IEEE** e **Vancouver**, permitindo sobrescritas institucionais em `ProjectSettings`. Campo explícito `is_validated` diferencia referências conferidas de rascunhos importados.

### Módulo 10 — Exportação de Documentos
- **Escopo:** Exportação fiel do Documento Mestre para **DOCX** e **PDF**, com suporte a: capa, folha de rosto, sumário automático, hierarquia de títulos/subtítulos, numeração de páginas, citações formatadas na norma escolhida, lista de referências automática, tabelas, imagens com legendas e configurações institucionais (margens, fonte, espaçamento, tamanho) definidas em modelo configurável.
- **Histórico:** Cada geração é persistida em `ExportedDocument` para rastreabilidade e re-download.

---

## 6. Fluxo de Utilização de Ponta a Ponta

```mermaid
flowchart LR
    A["1. Cadastro & Login"] --> B["2. Dashboard Real"]
    B --> C["3. Criar Projeto & Objetivos"]
    C --> D["4. Configurar Norma & Estrutura"]
    D --> E["5. Upload PDF/DOCX na Biblioteca"]
    E --> F["6. Extracao, Chunks & Metadados"]
    F --> G["7. Produzir Fichamentos (Manual/IA)"]
    G --> H["8. Ideias & Notas no Documento Mestre"]
    H --> I["9. Assistente IA (7 Modos + RAG)"]
    I --> J{"10. Revisao Humana"}
    J -->|"Aprova/Edita"| K["11. Nova Versao no Manuscrito"]
    J -->|"Rejeita"| I
    K --> L["12. Citacoes & Validacao de Referencias"]
    L --> M["13. Revisao Academica & Estrutural"]
    M --> N["14. Exportacao DOCX / PDF"]
```

| Etapa | Ação do Pesquisador | Módulo / Tela | Persistência Principal |
|---|---|---|---|
| 1–2 | Cria conta, acessa e visualiza métricas reais | Auth & Dashboard | `users`, `user_profiles`, `user_sessions` |
| 3–5 | Cria projeto, define tema/objetivos/metodologia e configura norma | Projetos & Configurações | `academic_projects`, `project_settings`, `research_objectives`, `research_methodology`, `project_sections` |
| 6–7 | Envia PDFs/DOCX, classifica e valida metadados | Biblioteca Acadêmica | `academic_documents`, `document_metadata`, `document_chunks` |
| 8 | Cria fichamentos manuais ou com apoio da IA e os aprova | Fichamentos | `literature_notes`, `literature_reviews` |
| 9 | Organiza ideias, argumentos e rascunhos por seção | Documento Mestre | `research_notes`, `project_sections`, `section_versions` |
| 10–11 | Consulta IA contextual (Modos 1–7), revisa fontes e aprova/rejeita | Assistente de IA | `ai_conversations`, `ai_messages`, `ai_interaction_logs` |
| 12–13 | Redige manuscrito, vincula citações e audita referências não usadas | Documento Mestre & Referências | `academic_references`, `citations`, `section_versions` |
| 14–15 | Executa revisão final (Modos 2 e 7) e exporta trabalho formatado | Exportação | `exported_documents`, `audit_logs` |

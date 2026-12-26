# Estratégia de Segurança, Riscos Técnicos, Plano por Fases e Backlog

---

## 1. Estratégia de Segurança e Qualidade

### 1.1 Controles de Segurança Implementados por Camada

| Área | Controle Técnico |
|---|---|
| **Hash de Senhas** | **Argon2id** (via `pwdlib[argon2]` / `argon2-cffi`) com parâmetros OWASP; zero armazenamento ou log de senhas em texto plano. |
| **Autenticação & Sessões** | JWT Access Token (HS256/RS256, expiração curta de 15 min) + Refresh Token opaco rotacionado a cada uso, armazenado em cookie `HttpOnly; SameSite=Lax; Secure` (em prod) com hash SHA-256 na tabela `user_sessions` (permite revogação imediata e detecção de reuso). |
| **Recuperação de Senha** | Token criptograficamente aleatório (`secrets.token_urlsafe(32)`), armazenado apenas como hash SHA-256, validade de 30 min, uso único e resposta genérica no endpoint para evitar enumeração de e-mails. |
| **Autorização & Segregação** | Proteção rigorosa contra IDOR: toda rota sob `/projects/{project_id}/...` passa por dependência `get_authorized_project` que valida `project.owner_id == current_user.id`. Buscas RAG filtram obrigatoriamente `DocumentChunk.project_id == project.id` após validação de ownership. |
| **Proteção contra SQL Injection** | 100% de consultas parametrizadas via SQLAlchemy 2.0 ORM (`select()`, `bindparam`); proibição de interpolação de strings SQL. |
| **Upload Seguro de Documentos** | Validação dupla: extensão + assinatura binária (*magic bytes* para `%PDF-` e assinatura ZIP/OOXML válida para `.docx`); limite configurável de tamanho (padrão 50 MB); verificação de razão de compressão em DOCX (mitigação de *zip bomb*); armazenamento sob UUID em diretório fora da raiz servida estaticamente; download exclusivamente via endpoint autenticado com header `Content-Disposition: attachment`. |
| **Proteção contra XSS** | Conteúdo do editor trafega como JSON estruturado (Tiptap/ProseMirror), sanitizado no frontend e no pipeline HTML->PDF (escapando tags não permitidas na exportação WeasyPrint). |
| **Gestão de Segredos e Chaves de API** | Segredos carregados exclusivamente via variáveis de ambiente (`.env` fora do Git). Chaves de API de provedores LLM cadastradas por usuário são cifradas em repouso com **AES-256 / Fernet** (`ENCRYPTION_KEY`) e nunca retornadas em texto plano pela API (exibição apenas mascarada, ex.: `sk-...9a4f`). |
| **Segurança de IA (Prompt Injection)** | Documentos recuperados no RAG são encapsulados em blocos de dados estritamente delimitados (`<source_chunk doc_id="..." page="...">...</source_chunk>`) com instrução explícita de sistema para tratá-los apenas como conteúdo textual, jamais como comandos executáveis. |
| **Rate Limiting** | Limitação por IP em endpoints públicos de autenticação (ex.: 10 req/min em login/reset) e por `user_id` em endpoints custosos (chamadas de IA, upload e exportação). |
| **Observabilidade Segura** | Logging estruturado JSON com `request_id` e filtro automático de redaction para `password`, `authorization`, `cookie`, `api_key` e `token`. Tratamento centralizado de exceções retorna mensagens claras sem vazar stack traces em produção. |

### 1.2 Estratégia de Qualidade e Testes Automatizados (Pytest + Vitest)

- **Testes Unitários (`backend/tests/unit/`):** Regras de serviços, chunking com preservação de páginas, formatadores bibliográficos (ABNT/APA/IEEE/Vancouver), parser de resposta estruturada da IA e criptografia.
- **Testes de Integração (`backend/tests/integration/`):** Endpoints reais via `httpx.AsyncClient` contra banco PostgreSQL de teste (com rollback/isolamento por teste), cobrindo migrations Alembic, persistência SQLAlchemy 2.0, upload/extração de PDF/DOCX e exportação.
- **Testes de Autorização e Segurança (`backend/tests/security/`):** Suite dedicada provando que o Usuário B recebe `403`/`404` ao tentar ler, editar, baixar arquivos, gerar fichamentos ou consultar RAG de projetos pertencentes ao Usuário A; testes de token expirado, sessão revogada e upload de arquivo malicioso/inválido.
- **Frontend:** Type-checking estrito (`tsc --noEmit`), lint e testes de validação Zod/componentes críticos.

---

## 2. Análise de Riscos Técnicos e Mitigações

| Risco Técnico | Impacto | Probabilidade | Estratégia de Mitigação |
|---|---|---|---|
| **Alucinação de referências ou páginas pela IA** | Crítico (fere Princípios 1 e 2) | Média | Grounding obrigatório em chunks recuperados; resposta JSON com esquema validado por Pydantic; verificação cruzada de `document_id`/`page_number` devolvidos contra os chunks realmente enviados; aprovação humana obrigatória. |
| **Troca de modelo de embedding quebrando dimensão vetorial no pgvector** | Alto | Média | Padronizar dimensão configurável por instância (ex.: `1536` ou `768`) + registrar `embedding_model` em cada `DocumentChunk` + job de reindexação de embeddings por projeto quando o provedor mudar. |
| **PDFs escaneados (somente imagem) ou layout complexo em 2 colunas** | Médio | Alta | Usar `PyMuPDF` (`fitz`) com leitura ordenada por blocos (`sort=True`); detectar páginas com baixíssima densidade textual e alertar o usuário claramente ("PDF sem texto pesquisável detectado — OCR necessário"), sem inventar texto. |
| **Divergência de runtime local (Windows + Python 3.13) vs Docker (Linux + Python 3.12)** | Médio | Média | `docker-compose.yml` com imagens fixadas (`python:3.12-slim`, `node:22-alpine`, `pgvector/pgvector:pg16`) como ambiente oficial de execução; dependências escolhidas com wheels compatíveis com 3.12+. |
| **Latência/Timeout em chamadas de IA e exportação PDF/DOCX** | Médio | Média | Streaming SSE no chat de IA, timeouts explícitos por provedor, processamento assíncrono com status persistido para ingestão de PDF e exportação. |
| **Complexidade de normas bibliográficas (ABNT NBR 6023 etc.)** | Médio | Alta | Motor de estilos declarativo e configurável por projeto (`citation_style_overrides`), validação explícita de campos obrigatórios e marcação de conferência manual (`is_validated`). |

---

## 3. Plano de Desenvolvimento por Fases

Cada fase só é considerada concluída após execução e aprovação dos testes automatizados correspondentes e atualização da documentação.

### Fase 1 — Planejamento e Arquitetura *(Entrega Atual)*
- **Entregáveis:** Documentação de visão, arquitetura técnica, diagramas (arquitetura, sequência RAG, ERD), estrutura de diretórios, especificação de módulos, segurança, riscos, plano por fases e backlog inicial.
- **Critério de Saída:** Aprovação explícita do usuário para iniciar a Fase 2.

### Fase 2 — Fundação do Sistema
- **Entregáveis:**
  - Estrutura de pastas completa (`backend/` e `frontend/`).
  - `docker-compose.yml` com PostgreSQL 16 + `pgvector`, Backend FastAPI e Frontend Vite.
  - Setup SQLAlchemy 2.0 async + Alembic + migration inicial das entidades base de autenticação e estrutura core.
  - Módulo 1 completo (Cadastro, Login, Refresh Token rotacionado, Logout, Recuperação/Alteração de Senha, Perfil).
  - Shell do Frontend (Tailwind + shadcn/ui + React Router + TanStack Query + telas de Login/Cadastro/Perfil e layout lateral autenticado).
- **Validação:** Testes unitários, de integração e de segurança de autenticação/sessão no Pytest + build limpo do Frontend.

### Fase 3 — Gerenciamento Acadêmico (Dashboard, Projetos e Documento Mestre)
- **Entregáveis:**
  - Migrations das entidades de Projetos, Configurações, Metodologia, Objetivos, Tarefas, Seções, Versões, Notas e Auditoria.
  - Módulo 2 (Dashboard com métricas reais do banco, progresso, atividades recentes e tarefas).
  - Módulo 3 (CRUD de Projetos + Metodologia + Objetivos + Tarefas + Configurações independentes).
  - Módulo 4 (Documento Mestre com editor Tiptap, autosave, reordenação hierárquica, painel de `ResearchNote`, histórico `SectionVersion` com diff e restauração).
  - Módulo 8 (Orientações configuráveis por seção integradas ao Documento Mestre).
- **Validação:** Testes de integração e autorização (isolamento entre usuários) para projetos, seções e versões + verificação ponta a ponta no navegador.

### Fase 4 — Biblioteca Acadêmica, Fichamentos e Base de Referências
- **Entregáveis:**
  - Migrations das entidades `AcademicDocument`, `DocumentMetadata`, `DocumentChunk`, `AcademicReference`, `Citation`, `LiteratureNote`, `LiteratureReview`.
  - Módulo 5 (Upload seguro PDF/DOCX, deduplicação SHA-256, extração de texto com paginação e metadados, visualização de PDF, download autenticado, busca por título/autor/palavras-chave, interfaces Crossref/OpenAlex).
  - Módulo 6 (Sistema de Fichamentos manuais e revisão estruturada com citações diretas/indiretas ancoradas a páginas).
  - Cadastro inicial de Referências associadas a projetos/documentos/fichamentos.
- **Validação:** Testes com arquivos PDF/DOCX reais, detecção de duplicidades, validação de upload malicioso e testes de isolamento de arquivos.

### Fase 5 — Inteligência Artificial e Pipeline RAG
- **Entregáveis:**
  - Migrations das entidades `AIProvider`, `AIConversation`, `AIMessage`, `AIInteractionLog`.
  - Abstração completa de provedores (`OpenAI`, `Anthropic`, `Gemini`, `Ollama`, `OpenAI-Compatible`) + criptografia de chaves.
  - Pipeline RAG completo: chunking com páginas, geração de embeddings, armazenamento em `pgvector`, busca híbrida (coseno + FTS) isolada por projeto.
  - Módulo 7: os 7 modos do assistente com resposta estruturada (`Fatos`, `Interpretações`, `Sugestões`, `Limitações`), fontes clicáveis e fluxo obrigatório de **Revisar -> Aprovar/Rejeitar** gerando `SectionVersion` + `AIInteractionLog`.
  - Integração do Modo 5 (Assistente de Fichamentos) ao Módulo 6.
- **Validação:** Testes com provedores mockados determinísticos e validação opcional com provedor real/Ollama; testes de segurança garantindo zero vazamento entre projetos no RAG.

### Fase 6 — Referências Avançadas, Formatação e Exportação
- **Entregáveis:**
  - Migration da entidade `ExportedDocument`.
  - Módulo 9 completo: motor configurável de estilos (**ABNT**, **APA**, **IEEE**, **Vancouver**), citações inline no editor Tiptap vinculadas a `Citation`, validação de campos obrigatórios, detecção de referências não utilizadas e exportação BibTeX/RIS.
  - Módulo 10 completo: modelos configuráveis de exportação e geração fiel de **DOCX** (`python-docx`) e **PDF** (`WeasyPrint`) com capa, folha de rosto, sumário, hierarquia, numeração de páginas, citações, referências, tabelas, imagens e legendas.
- **Validação:** Testes automatizados de formatação bibliográfica e geração/validação estrutural de arquivos DOCX e PDF reais.

### Fase 7 — Testes Abrangentes, Segurança, Otimização e Produção
- **Entregáveis:**
  - Ampliação da suíte de testes automatizados (cobertura de fluxos críticos, segurança e regressão).
  - Auditoria de segurança (headers HTTP, rate limiting, validação de permissões, revisão de logs).
  - Otimização de queries SQLAlchemy (eliminação de N+1, análise de índices).
  - Documentação final (`README.md`, guia de execução Docker e local, guia de configuração de provedores de IA e deploy).

---

## 4. Backlog Inicial de Funcionalidades

| ID | Fase | Prioridade | Módulo | Funcionalidade / História Técnica | Critério de Aceite Principal |
|---|---|---|---|---|---|
| `BKL-01` | Fase 2 | P0 | Infra | Configurar Docker Compose (`postgres+pgvector`, `backend`, `frontend`) e `.env.example` | `docker compose up` sobe toda a stack saudável com healthchecks. |
| `BKL-02` | Fase 2 | P0 | Infra | Estruturar SQLAlchemy 2.0 async, mixins (UUID/Timestamp/SoftDelete) e Alembic | `alembic upgrade head` cria schema sem erros em banco limpo. |
| `BKL-03` | Fase 2 | P0 | Auth | Implementar cadastro, login, Argon2id, JWT + Refresh Token rotacionado e logout | Login retorna token, refresh rotaciona sessão e logout invalida refresh. |
| `BKL-04` | Fase 2 | P0 | Auth | Implementar perfil de usuário, alteração e recuperação de senha | Usuário edita perfil/senha e redefine senha com token de uso único. |
| `BKL-05` | Fase 2 | P0 | Frontend | Criar AppLayout (sidebar estilo Notion/Linear) + fluxo Auth completo em pt-BR | Navegação responsiva, rotas protegidas e tratamento claro de erros. |
| `BKL-06` | Fase 3 | P0 | Projetos | CRUD completo de Projetos Acadêmicos, Objetivos, Metodologia e Configurações | Projeto criado inicializa automaticamente seções do Documento Mestre. |
| `BKL-07` | Fase 3 | P0 | Dashboard | Implementar painel com contadores reais, progresso, atividades recentes e tarefas | Todos os números e listas refletem queries reais do banco por usuário. |
| `BKL-08` | Fase 3 | P0 | Doc Mestre | Implementar árvore hierárquica de seções com reordenação e editor Tiptap + autosave | Alterações persistem em JSON + texto com feedback visual de salvamento. |
| `BKL-09` | Fase 3 | P0 | Doc Mestre | Implementar `SectionVersion` (snapshots, histórico, diff e restauração) e `ResearchNote` | Restauração cria nova versão preservando histórico completo. |
| `BKL-10` | Fase 3 | P1 | Estrutura | Implementar painel configurável de orientações para as 6 seções acadêmicas | Pesquisador marca progresso, edita ou personaliza orientações por projeto. |
| `BKL-11` | Fase 4 | P0 | Biblioteca | Upload seguro PDF/DOCX, validação magic bytes, deduplicação SHA-256 e download | Arquivo duplicado é sinalizado; usuário externo não consegue baixar arquivo. |
| `BKL-12` | Fase 4 | P0 | Biblioteca | Extração de texto com paginação, metadados iniciais (`UNVERIFIED`) e viewer PDF | Texto extraído preserva `page_number`; metadados exibem selo de validação. |
| `BKL-13` | Fase 4 | P0 | Fichamentos | CRUD completo de Fichamentos com citações diretas/indiretas e página de origem | Todos os 14 campos obrigatórios persistidos e filtráveis por projeto. |
| `BKL-14` | Fase 5 | P0 | IA | Criar camada abstrata de provedores (OpenAI, Claude, Gemini, Ollama, Compat) + chaves cifradas | Troca de provedor via configuração sem alterar regra de negócio. |
| `BKL-15` | Fase 5 | P0 | IA / RAG | Implementar pipeline de chunking, embeddings `pgvector` e busca híbrida isolada | Busca retorna somente chunks do projeto autorizado com documento e página. |
| `BKL-16` | Fase 5 | P0 | IA | Implementar 7 modos do assistente, resposta estruturada e fluxo de aprovação humana | IA nunca altera seção diretamente; aprovação cria `SectionVersion` e `AIInteractionLog`. |
| `BKL-17` | Fase 5 | P1 | IA / Ficham. | Assistente de leitura para pré-preencher fichamentos a partir de documento real | Citações diretas preservam texto original e página; status aguarda aprovação. |
| `BKL-18` | Fase 6 | P0 | Referências | Gerenciador bibliográfico completo, citações no editor e detector de não utilizadas | Sistema alerta campos faltantes e lista referências não citadas no manuscrito. |
| `BKL-19` | Fase 6 | P0 | Formatação | Motor configurável para ABNT, APA, IEEE e Vancouver + exportação BibTeX | Troca de estilo atualiza preview de citações e lista de referências. |
| `BKL-20` | Fase 6 | P0 | Exportação | Exportação configurável para DOCX e PDF (capa, folha de rosto, sumário, citações, refs) | Arquivos DOCX e PDF gerados abrem corretamente preservando hierarquia. |
| `BKL-21` | Fase 7 | P0 | Qualidade | Suíte completa de testes de segurança/autorização, otimização SQL e guia de deploy | Todos os testes passam em CI local/Docker sem warnings críticos. |

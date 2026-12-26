# Arquitetura do Banco de Dados e Modelo Entidade-Relacionamento

> **SGBD:** PostgreSQL 16 + extensão `pgvector`
> **ORM:** SQLAlchemy 2.0 (Declarative Mapping com `Mapped[]` e `mapped_column()`)
> **Migrations:** Alembic (suporte assíncrono)

---

## 1. Padrões Globais de Modelagem

Todas as entidades seguem padrões estritos de engenharia de dados:

1. **Identificadores UUID v4 (`id: Mapped[uuid.UUID]`):** Evitam enumeração sequencial de recursos (mitigação contra IDOR) e facilitam integrações futuras.
2. **Carimbos de Tempo (`TimestampMixin`):** `created_at` e `updated_at` em UTC (`TIMESTAMP WITH TIME ZONE`), populados no banco (`server_default=func.now()`).
3. **Exclusão Lógica (`SoftDeleteMixin`):** Aplicada a entidades de conteúdo do usuário (`AcademicProject`, `ProjectSection`, `ResearchNote`, `AcademicDocument`, `AcademicReference`, `LiteratureNote`, `LiteratureReview`, `ResearchTask`, `AIConversation`) via `deleted_at: Mapped[datetime | None]`. Entidades de auditoria e versões históricas (`SectionVersion`, `AIInteractionLog`, `AuditLog`) são **append-only** (imutáveis).
4. **Integridade Referencial:** Foreign Keys explícitas com políticas `ON DELETE` adequadas (`CASCADE` para filhos estritamente dependentes como `DocumentChunk` ou `UserProfile`; `SET NULL` para referências opcionais em logs históricos).
5. **Isolamento de Tenant / Usuário:** Toda entidade raiz de projeto carrega `project_id` (e o projeto carrega `owner_id -> users.id`). Buscas vetoriais em `document_chunks` também replicam `project_id` (desnormalização controlada com FK + índice) para permitir filtragem rápida antes/durante a busca vetorial sem joins custosos.
6. **Índices e Constraints:**
   - Índices B-Tree em todas as chaves estrangeiras e campos de filtro frequente (`owner_id`, `project_id`, `status`, `deleted_at`, `created_at`).
   - Índices parciais de unicidade (`WHERE deleted_at IS NULL`), ex.: unicidade de `(project_id, file_hash_sha256)` em `academic_documents` para prevenção de duplicidades ativas.
   - Índice **GIN** em `document_chunks.search_vector` (`tsvector` em português) para busca lexical.
   - Índice **HNSW** (`vector_cosine_ops`) em `document_chunks.embedding` para busca semântica de baixa latência.
   - Constraints `CHECK` para intervalos válidos (ex.: `word_count >= 0`, `page_number >= 1`, `order_index >= 0`).

---

## 2. Diagrama Entidade-Relacionamento (ERD)

```mermaid
erDiagram
    User ||--|| UserProfile : "possui"
    User ||--o{ UserSession : "mantem"
    User ||--o{ AcademicProject : "cria"
    User ||--o{ AIProvider : "configura"
    User ||--o{ AuditLog : "gera"

    AcademicProject ||--|| ProjectSettings : "configura"
    AcademicProject ||--o| ResearchMethodology : "define"
    AcademicProject ||--o{ ResearchObjective : "estabelece"
    AcademicProject ||--o{ ResearchTask : "planeja"
    AcademicProject ||--o{ ProjectSection : "estrutura"
    AcademicProject ||--o{ ResearchNote : "registra"
    AcademicProject ||--o{ AcademicDocument : "armazena"
    AcademicProject ||--o{ AcademicReference : "gerencia"
    AcademicProject ||--o{ LiteratureNote : "produz"
    AcademicProject ||--o{ LiteratureReview : "sintetiza"
    AcademicProject ||--o{ AIConversation : "dialoga"
    AcademicProject ||--o{ AIInteractionLog : "audita_ia"
    AcademicProject ||--o{ ExportedDocument : "exporta"
    AcademicProject ||--o{ AuditLog : "registra_auditoria"

    ProjectSection ||--o{ ProjectSection : "subsecao_de"
    ProjectSection ||--o{ SectionVersion : "versiona"
    ProjectSection ||--o{ ResearchNote : "anota"
    ProjectSection ||--o{ Citation : "cita"
    ProjectSection ||--o{ AIConversation : "contextualiza"
    ProjectSection ||--o{ ResearchTask : "vincula"

    AcademicDocument ||--|| DocumentMetadata : "extrai"
    AcademicDocument ||--o{ DocumentChunk : "fragmenta"
    AcademicDocument ||--o| AcademicReference : "origina"
    AcademicDocument ||--o{ LiteratureNote : "fundamenta"

    AcademicReference ||--o{ Citation : "referenciada_em"
    AcademicReference ||--o{ LiteratureNote : "associada_a"

    AIConversation ||--o{ AIMessage : "contem"
    AIProvider ||--o{ AIInteractionLog : "executa"
    AIMessage ||--o| AIInteractionLog : "registra_uso"
    SectionVersion ||--o| AIInteractionLog : "originada_de"

    User {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        boolean is_active
        boolean is_verified
        timestamp last_login_at
        timestamp created_at
        timestamp updated_at
    }

    UserProfile {
        uuid id PK
        uuid user_id FK
        string institution
        string department
        string academic_degree
        string research_area
        string orcid
        string bio
        string preferred_citation_style
        timestamp created_at
        timestamp updated_at
    }

    UserSession {
        uuid id PK
        uuid user_id FK
        string refresh_token_hash UK
        string ip_address
        string user_agent
        timestamp expires_at
        timestamp revoked_at
        timestamp created_at
    }

    AcademicProject {
        uuid id PK
        uuid owner_id FK
        string title
        string theme
        string knowledge_area
        string work_type
        string institution
        string course
        string advisor_name
        text research_problem
        text research_question
        text general_objective
        text justification
        text methodology_summary
        date start_date
        date deadline_date
        string status
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    ProjectSettings {
        uuid id PK
        uuid project_id FK
        string citation_style
        jsonb citation_style_overrides
        jsonb section_guidelines_config
        jsonb export_template_config
        uuid default_ai_provider_id FK
        int target_word_count
        timestamp created_at
        timestamp updated_at
    }

    ProjectSection {
        uuid id PK
        uuid project_id FK
        uuid parent_section_id FK
        string section_type
        string title
        int order_index
        string status
        jsonb content_json
        text content_text
        int word_count
        int current_version_number
        jsonb guidance_checklist
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    SectionVersion {
        uuid id PK
        uuid section_id FK
        uuid created_by FK
        int version_number
        jsonb content_json
        text content_text
        int word_count
        string change_source
        string change_summary
        timestamp created_at
    }

    ResearchNote {
        uuid id PK
        uuid project_id FK
        uuid section_id FK
        uuid author_id FK
        string note_type
        string title
        text content
        jsonb tags
        jsonb linked_references
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    AcademicDocument {
        uuid id PK
        uuid project_id FK
        uuid uploaded_by FK
        string original_filename
        string storage_key UK
        string mime_type
        bigint file_size_bytes
        string file_hash_sha256
        string category
        jsonb tags
        int page_count
        string processing_status
        text processing_error
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    DocumentMetadata {
        uuid id PK
        uuid document_id FK
        string extracted_title
        jsonb authors
        int publication_year
        string journal_or_publisher
        string doi
        string isbn
        string language
        jsonb keywords
        text abstract
        string validation_status
        string extraction_source
        timestamp validated_at
        timestamp created_at
        timestamp updated_at
    }

    DocumentChunk {
        uuid id PK
        uuid document_id FK
        uuid project_id FK
        int chunk_index
        int page_number
        int char_start
        int char_end
        text content
        int token_count
        vector embedding
        string embedding_model
        tsvector search_vector
        timestamp created_at
    }

    AcademicReference {
        uuid id PK
        uuid project_id FK
        uuid document_id FK
        string reference_type
        string citation_key
        string title
        jsonb authors
        int year
        string publisher
        string journal
        string volume
        string issue
        string pages
        string edition
        string city
        string doi
        string isbn
        string url
        date access_date
        jsonb extra_fields
        boolean is_validated
        string validation_source
        timestamp validated_at
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    Citation {
        uuid id PK
        uuid project_id FK
        uuid section_id FK
        uuid reference_id FK
        string citation_type
        string page_reference
        text quoted_text
        text context_snippet
        timestamp created_at
        timestamp updated_at
    }

    LiteratureNote {
        uuid id PK
        uuid project_id FK
        uuid document_id FK
        uuid reference_id FK
        uuid created_by FK
        string title
        text study_objective
        text research_problem
        text theoretical_framework
        text methodology
        text main_results
        text contributions
        text limitations
        jsonb key_concepts
        jsonb direct_quotes
        jsonb indirect_quotes
        string source_pages
        text researcher_observations
        jsonb keywords
        boolean ai_assisted
        string approval_status
        timestamp approved_at
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    LiteratureReview {
        uuid id PK
        uuid project_id FK
        uuid created_by FK
        string title
        text topic_scope
        text convergences
        text divergences
        text identified_gaps
        text synthesis
        jsonb reference_ids
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    ResearchMethodology {
        uuid id PK
        uuid project_id FK
        text general_overview
        string epistemological_orientation
        string research_approach
        string research_strategy
        text empirical_context
        text data_collection_techniques
        text generated_data_description
        text data_analysis_procedures
        jsonb methodological_decisions
        text ethical_considerations
        timestamp created_at
        timestamp updated_at
    }

    ResearchObjective {
        uuid id PK
        uuid project_id FK
        string objective_type
        text description
        int order_index
        string status
        timestamp created_at
        timestamp updated_at
    }

    ResearchTask {
        uuid id PK
        uuid project_id FK
        uuid section_id FK
        string title
        text description
        string priority
        string status
        date due_date
        timestamp completed_at
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    AIProvider {
        uuid id PK
        uuid user_id FK
        string name
        string provider_type
        string model_name
        string embedding_model_name
        string base_url
        text api_key_encrypted
        jsonb default_params
        boolean is_active
        boolean is_default
        timestamp created_at
        timestamp updated_at
    }

    AIConversation {
        uuid id PK
        uuid project_id FK
        uuid section_id FK
        uuid user_id FK
        string assistant_mode
        string title
        timestamp deleted_at
        timestamp created_at
        timestamp updated_at
    }

    AIMessage {
        uuid id PK
        uuid conversation_id FK
        string role
        text content
        jsonb structured_response
        jsonb retrieved_sources
        int input_tokens
        int output_tokens
        int latency_ms
        timestamp created_at
    }

    AIInteractionLog {
        uuid id PK
        uuid user_id FK
        uuid project_id FK
        uuid section_id FK
        uuid message_id FK
        uuid provider_id FK
        uuid applied_version_id FK
        string provider_type
        string model_name
        string assistant_mode
        string approval_status
        text researcher_feedback
        timestamp decided_at
        timestamp created_at
    }

    ExportedDocument {
        uuid id PK
        uuid project_id FK
        uuid created_by FK
        string export_format
        string citation_style
        jsonb template_snapshot
        string storage_key
        bigint file_size_bytes
        string status
        text error_message
        timestamp created_at
    }

    AuditLog {
        uuid id PK
        uuid user_id FK
        uuid project_id FK
        string entity_type
        uuid entity_id
        string action
        jsonb old_values
        jsonb new_values
        string ip_address
        string user_agent
        timestamp created_at
    }
```

---

## 3. Explicação dos Grupos de Entidades e Relacionamentos

### 3.1 Identidade e Sessão (`User`, `UserProfile`, `UserSession` + `PasswordResetToken`)
- `User` (1:1 `UserProfile`): separa credenciais de autenticação dos dados acadêmicos do pesquisador.
- `UserSession` (N:1 `User`): armazena apenas o hash SHA-256 do refresh token para rotação segura e revogação por dispositivo ou global.
- `PasswordResetToken` (N:1 `User`): tabela auxiliar de segurança para recuperação de senha com expiração curta e uso único (`used_at`).

### 3.2 Núcleo do Projeto e Planejamento (`AcademicProject`, `ProjectSettings`, `ResearchMethodology`, `ResearchObjective`, `ResearchTask`)
- `AcademicProject` é a fronteira principal de isolamento de dados (todo projeto pertence a um `owner_id`, já estruturado para suportar futura tabela `ProjectMember` para coautores e orientadores).
- `ProjectSettings` (1:1) armazena configurações independentes de estilo bibliográfico, overrides institucionais, checklist de orientações das seções e template de exportação.
- `ResearchMethodology` (1:1) formaliza a orientação epistemológica, estratégia e o array estruturado `methodological_decisions` (`[{decision, rationale, decided_at}]`), garantindo o Princípio 7.
- `ResearchObjective` (N:1) organiza objetivo geral e objetivos específicos rastreáveis.
- `ResearchTask` (N:1) controla prazos e pendências exibidos diretamente no Dashboard.

### 3.3 Documento Mestre e Versionamento (`ProjectSection`, `SectionVersion`, `ResearchNote`)
- `ProjectSection` possui autorrelacionamento (`parent_section_id`) para permitir capítulos, seções e subseções de profundidade arbitrária, mantendo `order_index` para reordenação.
- `SectionVersion` (N:1, imutável) grava cada snapshot salvo manualmente, restaurado ou originado de sugestão aprovada de IA (`change_source`: `MANUAL | AUTOSAVE_CHECKPOINT | AI_APPROVED | RESTORE`), com unicidade `(section_id, version_number)`.
- `ResearchNote` (N:1 projeto, opcional N:1 seção) armazena ideias, argumentos, anotações, trechos de fontes, relações entre autores e decisões de pesquisa vinculadas à seção.

### 3.4 Biblioteca, Extração e RAG (`AcademicDocument`, `DocumentMetadata`, `DocumentChunk`)
- `AcademicDocument` guarda metadados do arquivo físico (`storage_key`, `file_hash_sha256`, `processing_status`). Índice único parcial `(project_id, file_hash_sha256) WHERE deleted_at IS NULL` detecta duplicidade exata no projeto.
- `DocumentMetadata` (1:1) guarda metadados extraídos e seu status explícito de validação (`UNVERIFIED`, `VERIFIED_USER`, `VERIFIED_EXTERNAL`).
- `DocumentChunk` (N:1) armazena fragmentos textuais com `page_number`, offsets (`char_start`, `char_end`), vetor `embedding` (`pgvector`) e `search_vector` (`tsvector`) para busca híbrida.

### 3.5 Referências, Citações e Fichamentos (`AcademicReference`, `Citation`, `LiteratureNote`, `LiteratureReview`)
- `AcademicReference` centraliza a bibliografia validável do projeto (`is_validated`), podendo ser vinculada a um `AcademicDocument` da biblioteca.
- `Citation` liga `ProjectSection` a `AcademicReference`, permitindo identificar com uma query SQL simples todas as referências cadastradas que ainda não foram citadas no manuscrito (`LEFT JOIN citations ... WHERE citations.id IS NULL`).
- `LiteratureNote` modela integralmente os **Fichamentos Inteligentes**, com `direct_quotes` JSONB preservando `{text, page_number, chunk_id}` para impedir invenção de páginas ou citações.
- `LiteratureReview` armazena matrizes e sínteses comparativas de literatura (convergências, divergências e lacunas entre autores).

### 3.6 Governança de IA, Exportação e Auditoria (`AIProvider`, `AIConversation`, `AIMessage`, `AIInteractionLog`, `ExportedDocument`, `AuditLog`)
- `AIProvider` guarda configurações de LLMs com `api_key_encrypted` (nunca em texto plano).
- `AIConversation` e `AIMessage` preservam o histórico contextual por projeto e modo (1 a 7), guardando em `structured_response` a separação entre fatos das fontes, interpretações, sugestões e limitações.
- `AIInteractionLog` vincula a resposta da IA ao seu provedor, modelo, aprovação/rejeição humana e eventual `SectionVersion` gerada — cumprindo integralmente o Princípio 9.
- `ExportedDocument` registra cada geração DOCX/PDF com snapshot do template usado.
- `AuditLog` registra trilha imutável das operações críticas para rastreabilidade, segurança e feed de atividades recentes no Dashboard.

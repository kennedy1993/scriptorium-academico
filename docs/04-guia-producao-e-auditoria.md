# Guia de Produção, Auditoria de Segurança e Operação

## 1. Checklist de Prontidão para Produção

Antes de subir com `docker-compose.prod.yml`:

1. **Segredos Fortes (`backend/.env.prod`):**
   - `ENVIRONMENT=production` (desabilita `/docs` e `/redoc`, ativa HSTS e valida segredos no startup).
   - `COOKIE_SECURE=true` (obrigatório sob HTTPS).
   - Gere `JWT_SECRET_KEY`: `python -c "import secrets; print(secrets.token_urlsafe(64))"`
   - Gere `ENCRYPTION_KEY` (Fernet 32 bytes): `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
2. **TLS / Proxy Reverso:**
   - Coloque Nginx/Caddy/Cloudflare na frente do frontend e da API terminando HTTPS.
   - Configure `CORS_ORIGINS` e `FRONTEND_URL` exclusivamente para o domínio de produção.
3. **E-mail Transacional (Recuperação de Senha):**
   - Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` e `SMTP_FROM_EMAIL`.
4. **Backup e Persistência:**
   - Agende `pg_dump` diário do volume `postgres_prod_data` e backup do volume `backend_prod_storage` (ou substitua `StorageBackend` por S3/GCS).
5. **Escala de Rate Limiting:**
   - Em deploy com múltiplos workers/réplicas, substitua o backend em memória em `app/core/rate_limit.py` por Redis compartilhado.

## 2. Revisão dos 10 Princípios Fundamentais

| Princípio | Verificação Implementada |
|---|---|
| 1. Fundamentação em fontes verificáveis | RAG devolve `chunk_id`, `document_id`, `filename` e `page_number`. |
| 2. Zero invenção de autores/referências/páginas | Prompts restritivos + metadados nascem `UNVERIFIED` + validação estrita de `page_number` no fichamento assistido. |
| 3. Explicitação de limitações | Campo `limitations` preenchido automaticamente quando não há fontes recuperadas. |
| 4. Separação de fatos, interpretações e sugestões | Schema JSON estruturado renderizado em 4 blocos distintos na UI. |
| 5. Aprovação humana obrigatória | Nenhuma escrita automática em `ProjectSection`; somente `POST /interactions/{id}/decision` cria `SectionVersion(AI_APPROVED)`. |
| 6. Histórico de versões | `SectionVersion` imutável com diff linha a linha e restauração gerando nova versão. |
| 7. Decisões metodológicas autorais | `ResearchMethodology.methodological_decisions` mantida pelo pesquisador com justificativa e data. |
| 8. Estruturas configuráveis | Seções hierárquicas, checklists do Módulo 8, normas bibliográficas e templates de exportação personalizáveis por projeto. |
| 9. Registro transparente de IA | `AIInteractionLog` auditável na UI e exportável como anexo opcional em DOCX/PDF. |
| 10. Privacidade e segurança | Argon2id, JWT curto + Refresh rotacionado HttpOnly, isolamento por `owner_id`/`project_id` testado em suíte dedicada, cifragem Fernet e sanitização XSS. |

## 3. Comandos de Operação e Verificação

```powershell
# Ambiente de desenvolvimento
docker compose up -d --build

# Ambiente de producao
docker compose -f docker-compose.prod.yml up -d --build

# Rodar migrations manualmente
docker compose exec backend alembic upgrade head

# Executar toda a suite de testes automatizados (unitarios + integracao + seguranca)
docker compose exec backend pytest -v

# Lint do backend
docker compose exec backend ruff check app tests

# Build otimizado do frontend
Set-Location frontend; npm run build
```

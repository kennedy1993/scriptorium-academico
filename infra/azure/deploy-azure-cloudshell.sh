#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Deploy Automatizado do Scriptorium via Azure Cloud Shell (Bash)
# Assinatura recomendada: Azure for Students
# Uso:
#   bash infra/azure/deploy-azure-cloudshell.sh
#   ou customizando:
#   LOCATION=eastus2 SUFFIX=prof2026 bash infra/azure/deploy-azure-cloudshell.sh
# ==============================================================================

RESOURCE_GROUP="${RESOURCE_GROUP:-rg-scriptorium}"
LOCATION="${LOCATION:-eastus2}"
SUFFIX="${SUFFIX:-acad$((RANDOM % 9000 + 1000))}"
PG_ADMIN_USER="${PG_ADMIN_USER:-scriptoriumadmin}"

echo "=== Deploy Scriptorium no Microsoft Azure (Cloud Shell) ==="
echo "Resource Group : $RESOURCE_GROUP"
echo "Regiao         : $LOCATION"
echo "Sufixo         : $SUFFIX"
echo ""

az account show --output none
echo "[OK] Conta Azure autenticada: $(az account show --query name -o tsv)"

az extension add --name containerapp --upgrade --only-show-errors >/dev/null 2>&1 || true

# Gera segredos criptograficamente seguros
PG_PASSWORD="Sc!$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')9a"
JWT_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
FERNET_KEY="$(python3 -c 'import os, base64; print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"

CLEAN_SUFFIX="$(echo "$SUFFIX" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9')"
PG_SERVER="pg-scriptorium-${CLEAN_SUFFIX}"
STORAGE_NAME="stscriptorium${CLEAN_SUFFIX}"
STORAGE_NAME="${STORAGE_NAME:0:24}"
ACA_ENV="cae-scriptorium-${CLEAN_SUFFIX}"
ACA_APP="ca-scriptorium-api-${CLEAN_SUFFIX}"
SWA_NAME="swa-scriptorium-${CLEAN_SUFFIX}"

echo "[1/7] Criando Resource Group '$RESOURCE_GROUP'..."
az group create --name "$RESOURCE_GROUP" --location "$LOCATION" --output none

echo "[2/7] Criando Azure Blob Storage '$STORAGE_NAME'..."
az storage account create \
  --name "$STORAGE_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --sku Standard_LRS \
  --kind StorageV2 \
  --allow-blob-public-access false \
  --output none

STORAGE_CONN="$(az storage account show-connection-string \
  --name "$STORAGE_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --query connectionString -o tsv)"

az storage container create \
  --name "scriptorium-files" \
  --connection-string "$STORAGE_CONN" \
  --public-access off \
  --output none

echo "[3/7] Criando PostgreSQL 16 Flexible Server '$PG_SERVER' (B1ms / Free Tier)..."
az postgres flexible-server create \
  --resource-group "$RESOURCE_GROUP" \
  --name "$PG_SERVER" \
  --location "$LOCATION" \
  --admin-user "$PG_ADMIN_USER" \
  --admin-password "$PG_PASSWORD" \
  --sku-name Standard_B1ms \
  --tier Burstable \
  --version 16 \
  --storage-size 32 \
  --public-access 0.0.0.0 \
  --yes \
  --output none

echo "      Habilitando extensao pgvector (VECTOR) e criando banco scriptorium_db..."
az postgres flexible-server parameter set \
  --resource-group "$RESOURCE_GROUP" \
  --server-name "$PG_SERVER" \
  --name azure.extensions \
  --value VECTOR \
  --output none

az postgres flexible-server db create \
  --resource-group "$RESOURCE_GROUP" \
  --server-name "$PG_SERVER" \
  --database-name scriptorium_db \
  --output none

PG_HOST="${PG_SERVER}.postgres.database.azure.com"
DATABASE_URL="postgresql+asyncpg://${PG_ADMIN_USER}:${PG_PASSWORD}@${PG_HOST}:5432/scriptorium_db?sslmode=require"

echo "[4/7] Criando Azure Static Web App (Free) '$SWA_NAME'..."
az staticwebapp create \
  --name "$SWA_NAME" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --sku Free \
  --output none

SWA_HOST="$(az staticwebapp show --name "$SWA_NAME" --resource-group "$RESOURCE_GROUP" --query defaultHostname -o tsv)"
FRONTEND_URL="https://${SWA_HOST}"
SWA_TOKEN="$(az staticwebapp secrets list --name "$SWA_NAME" --resource-group "$RESOURCE_GROUP" --query properties.apiKey -o tsv)"

echo "[5/7] Criando Azure Container Apps Environment '$ACA_ENV'..."
az containerapp env create \
  --name "$ACA_ENV" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --output none

echo "[6/7] Build remoto na nuvem e deploy do Backend '$ACA_APP' (pode levar ~3-5 min)..."
az containerapp up \
  --name "$ACA_APP" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --environment "$ACA_ENV" \
  --source ./backend \
  --ingress external \
  --target-port 8000 \
  --output none

az containerapp secret set \
  --name "$ACA_APP" \
  --resource-group "$RESOURCE_GROUP" \
  --secrets \
    "database-url=${DATABASE_URL}" \
    "jwt-secret=${JWT_SECRET}" \
    "encryption-key=${FERNET_KEY}" \
    "azure-storage-conn=${STORAGE_CONN}" \
  --output none

az containerapp update \
  --name "$ACA_APP" \
  --resource-group "$RESOURCE_GROUP" \
  --min-replicas 0 \
  --max-replicas 1 \
  --cpu 0.5 \
  --memory 1.0Gi \
  --set-env-vars \
    "ENVIRONMENT=production" \
    "COOKIE_SECURE=true" \
    "COOKIE_SAMESITE=none" \
    "DB_SSL_REQUIRE=true" \
    "STORAGE_BACKEND=azure_blob" \
    "AZURE_STORAGE_CONTAINER=scriptorium-files" \
    "DEFAULT_OLLAMA_ENABLED=false" \
    "CORS_ORIGINS=${FRONTEND_URL}" \
    "FRONTEND_URL=${FRONTEND_URL}" \
    "DATABASE_URL=secretref:database-url" \
    "JWT_SECRET_KEY=secretref:jwt-secret" \
    "ENCRYPTION_KEY=secretref:encryption-key" \
    "AZURE_STORAGE_CONNECTION_STRING=secretref:azure-storage-conn" \
  --output none

BACKEND_FQDN="$(az containerapp show --name "$ACA_APP" --resource-group "$RESOURCE_GROUP" --query properties.configuration.ingress.fqdn -o tsv)"
BACKEND_API_URL="https://${BACKEND_FQDN}/api/v1"

echo "[7/7] Build e publicacao do Frontend no Azure Static Web Apps..."
pushd frontend >/dev/null
npm ci
VITE_API_URL="$BACKEND_API_URL" npm run build
npx --yes @azure/static-web-apps-cli deploy ./dist --deployment-token "$SWA_TOKEN" --env production
popd >/dev/null

echo ""
echo "=================================================================="
echo " DEPLOY CONCLUIDO COM SUCESSO NO MICROSOFT AZURE!"
echo "=================================================================="
echo " Link do Sistema (envie para o seu pai): $FRONTEND_URL"
echo " API Backend (Healthcheck):              ${BACKEND_API_URL}/health"
echo " PostgreSQL Server:                      $PG_HOST"
echo " Azure Storage Account:                  $STORAGE_NAME"
echo "=================================================================="

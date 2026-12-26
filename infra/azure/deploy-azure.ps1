<#
.SYNOPSIS
    Provisiona e faz deploy do Scriptorium no Microsoft Azure (Azure for Students).
.DESCRIPTION
    Cria Resource Group, PostgreSQL Flexible Server (B1ms com extensao pgvector),
    Storage Account (Azure Blob Storage), Azure Container Apps (scale-to-zero) e
    Azure Static Web Apps (Free).
.EXAMPLE
    .\infra\azure\deploy-azure.ps1 -Location "eastus2" -Suffix "silva2026"
#>
param(
    [string]$ResourceGroup = "rg-scriptorium",
    [string]$Location = "eastus2",
    [string]$Suffix = ("acad" + (Get-Random -Minimum 1000 -Maximum 9999)),
    [string]$PostgresAdminUser = "scriptoriumadmin",
    [string]$BackendImage = ""
)

$ErrorActionPreference = "Stop"

Write-Host "=== Deploy Scriptorium no Microsoft Azure (Azure for Students) ===" -ForegroundColor Cyan

# Verifica login no Azure CLI
az account show --output none
if ($LASTEXITCODE -ne 0) {
    Write-Host "Faca login primeiro com: az login" -ForegroundColor Red
    exit 1
}

# Garante extensoes necessarias
az extension add --name containerapp --upgrade --only-show-errors | Out-Null

# Gera segredos fortes aleatorios
function New-RandomSecret([int]$Length = 48) {
    $bytes = New-Object byte[] $Length
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return [Convert]::ToBase64String($bytes).Replace("+", "-").Replace("/", "_").TrimEnd("=")
}

$PgPassword = "Sc!" + (New-RandomSecret 18) + "9a"
$JwtSecret = New-RandomSecret 48
$FernetBytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($FernetBytes)
$FernetKey = [Convert]::ToBase64String($FernetBytes).Replace("+", "-").Replace("/", "_")

$PgServerName = "pg-scriptorium-$Suffix".ToLower()
$StorageName = ("stscriptorium" + ($Suffix -replace "[^a-zA-Z0-9]", "")).ToLower()
if ($StorageName.Length -gt 24) { $StorageName = $StorageName.Substring(0, 24) }
$AcaEnvName = "cae-scriptorium-$Suffix".ToLower()
$AcaAppName = "ca-scriptorium-api-$Suffix".ToLower()
$SwaName = "swa-scriptorium-$Suffix".ToLower()

Write-Host "[1/6] Criando Resource Group '$ResourceGroup' em '$Location'..." -ForegroundColor Yellow
az group create --name $ResourceGroup --location $Location --output none

Write-Host "[2/6] Criando Azure Storage Account '$StorageName' (Blob Storage)..." -ForegroundColor Yellow
az storage account create `
    --name $StorageName `
    --resource-group $ResourceGroup `
    --location $Location `
    --sku Standard_LRS `
    --kind StorageV2 `
    --allow-blob-public-access false `
    --output none

$StorageConn = az storage account show-connection-string `
    --name $StorageName `
    --resource-group $ResourceGroup `
    --query connectionString -o tsv

az storage container create `
    --name "scriptorium-files" `
    --connection-string $StorageConn `
    --public-access off `
    --output none

Write-Host "[3/6] Criando Azure Database for PostgreSQL Flexible Server '$PgServerName' (B1ms / PG16)..." -ForegroundColor Yellow
az postgres flexible-server create `
    --resource-group $ResourceGroup `
    --name $PgServerName `
    --location $Location `
    --admin-user $PostgresAdminUser `
    --admin-password $PgPassword `
    --sku-name Standard_B1ms `
    --tier Burstable `
    --version 16 `
    --storage-size 32 `
    --public-access 0.0.0.0 `
    --yes `
    --output none

Write-Host "      Habilitando extensao pgvector e criando banco scriptorium_db..." -ForegroundColor Yellow
az postgres flexible-server parameter set `
    --resource-group $ResourceGroup `
    --server-name $PgServerName `
    --name azure.extensions `
    --value VECTOR `
    --output none

az postgres flexible-server db create `
    --resource-group $ResourceGroup `
    --server-name $PgServerName `
    --database-name scriptorium_db `
    --output none

$PgHost = "$PgServerName.postgres.database.azure.com"
$DatabaseUrl = "postgresql+asyncpg://${PostgresAdminUser}:${PgPassword}@${PgHost}:5432/scriptorium_db?sslmode=require"

Write-Host "[4/6] Criando Azure Static Web App (Free) '$SwaName'..." -ForegroundColor Yellow
az staticwebapp create `
    --name $SwaName `
    --resource-group $ResourceGroup `
    --location $Location `
    --sku Free `
    --output none

$SwaHost = az staticwebapp show --name $SwaName --resource-group $ResourceGroup --query defaultHostname -o tsv
$FrontendUrl = "https://$SwaHost"
$SwaDeployToken = az staticwebapp secrets list --name $SwaName --resource-group $ResourceGroup --query properties.apiKey -o tsv

Write-Host "[5/6] Criando Azure Container Apps Environment '$AcaEnvName'..." -ForegroundColor Yellow
az containerapp env create `
    --name $AcaEnvName `
    --resource-group $ResourceGroup `
    --location $Location `
    --output none

Write-Host "[6/6] Fazendo build e deploy do Backend '$AcaAppName' (scale-to-zero)..." -ForegroundColor Yellow
if ([string]::IsNullOrWhiteSpace($BackendImage)) {
    # Faz build direto a partir da pasta ./backend usando az containerapp up
    az containerapp up `
        --name $AcaAppName `
        --resource-group $ResourceGroup `
        --location $Location `
        --environment $AcaEnvName `
        --source ./backend `
        --ingress external `
        --target-port 8000 `
        --output none
} else {
    az containerapp create `
        --name $AcaAppName `
        --resource-group $ResourceGroup `
        --environment $AcaEnvName `
        --image $BackendImage `
        --ingress external `
        --target-port 8000 `
        --min-replicas 0 `
        --max-replicas 1 `
        --cpu 0.5 `
        --memory 1.0Gi `
        --output none
}

# Configura segredos, variaveis de ambiente e scale-to-zero
az containerapp secret set `
    --name $AcaAppName `
    --resource-group $ResourceGroup `
    --secrets `
        "database-url=$DatabaseUrl" `
        "jwt-secret=$JwtSecret" `
        "encryption-key=$FernetKey" `
        "azure-storage-conn=$StorageConn" `
    --output none

az containerapp update `
    --name $AcaAppName `
    --resource-group $ResourceGroup `
    --min-replicas 0 `
    --max-replicas 1 `
    --cpu 0.5 `
    --memory 1.0Gi `
    --set-env-vars `
        "ENVIRONMENT=production" `
        "COOKIE_SECURE=true" `
        "COOKIE_SAMESITE=none" `
        "DB_SSL_REQUIRE=true" `
        "STORAGE_BACKEND=azure_blob" `
        "AZURE_STORAGE_CONTAINER=scriptorium-files" `
        "DEFAULT_OLLAMA_ENABLED=false" `
        "CORS_ORIGINS=$FrontendUrl" `
        "FRONTEND_URL=$FrontendUrl" `
        "DATABASE_URL=secretref:database-url" `
        "JWT_SECRET_KEY=secretref:jwt-secret" `
        "ENCRYPTION_KEY=secretref:encryption-key" `
        "AZURE_STORAGE_CONNECTION_STRING=secretref:azure-storage-conn" `
    --output none

$BackendFqdn = az containerapp show `
    --name $AcaAppName `
    --resource-group $ResourceGroup `
    --query properties.configuration.ingress.fqdn -o tsv
$BackendApiUrl = "https://$BackendFqdn/api/v1"

Write-Host ""
Write-Host "=== INFRAESTRUTURA AZURE CRIADA COM SUCESSO ===" -ForegroundColor Green
Write-Host "Frontend URL (para enviar ao seu pai): $FrontendUrl" -ForegroundColor Cyan
Write-Host "Backend API URL:                       $BackendApiUrl" -ForegroundColor Cyan
Write-Host "PostgreSQL Server:                     $PgHost"
Write-Host "Storage Account:                       $StorageName"
Write-Host ""
Write-Host "Proximo passo para publicar o Frontend (execute na raiz do projeto):" -ForegroundColor Yellow
Write-Host "  Set-Location frontend"
Write-Host "  `$env:VITE_API_URL = '$BackendApiUrl'"
Write-Host "  npm run build"
Write-Host "  npx @azure/static-web-apps-cli deploy ./dist --deployment-token '$SwaDeployToken' --env production"

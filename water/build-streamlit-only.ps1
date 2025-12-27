# Script pour construire et pousser uniquement l'application Streamlit vers Docker Hub
# Usage: .\build-streamlit-only.ps1 [DOCKER_USERNAME] [IMAGE_PREFIX]

param(
    [string]$DOCKER_USERNAME = "",
    [string]$DOCKER_PASSWORD = "",
    [string]$IMAGE_PREFIX = "wq-microservice"
)

# Configuration
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

Write-Host "=== Build et Push Streamlit App (Port 8501) ===" -ForegroundColor Cyan
Write-Host "Répertoire de travail: $(Get-Location)" -ForegroundColor Gray

# Demander les credentials si non fournis
if ([string]::IsNullOrWhiteSpace($DOCKER_USERNAME)) {
    $DOCKER_USERNAME = Read-Host "Entrez votre nom d'utilisateur Docker Hub"
}

if ([string]::IsNullOrWhiteSpace($DOCKER_PASSWORD)) {
    $securePassword = Read-Host "Entrez votre mot de passe Docker Hub" -AsSecureString
    $BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
    $DOCKER_PASSWORD = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)
}

Write-Host "`n=== Connexion à Docker Hub ===" -ForegroundColor Cyan
echo $DOCKER_PASSWORD | docker login --username $DOCKER_USERNAME --password-stdin
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Erreur lors de la connexion à Docker Hub" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Connecté à Docker Hub en tant que $DOCKER_USERNAME" -ForegroundColor Green

# Configuration de l'image Streamlit
$imageName = "${IMAGE_PREFIX}-streamlit"
$fullImageName = "${DOCKER_USERNAME}/${imageName}:latest"
$buildContext = "."
$dockerfile = "Dockerfile"

Write-Host "`n=== Construction de l'image Streamlit ===" -ForegroundColor Cyan
Write-Host "   Contexte: $buildContext" -ForegroundColor Gray
Write-Host "   Dockerfile: $dockerfile" -ForegroundColor Gray
Write-Host "   Image: $fullImageName" -ForegroundColor Gray
Write-Host "   Port: 8501" -ForegroundColor Gray

# Construire l'image
docker build -f "$buildContext/$dockerfile" -t $fullImageName $buildContext

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Erreur lors de la construction de l'image" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Image construite avec succès" -ForegroundColor Green

# Demander confirmation avant de pousser
Write-Host "`n=== Poussage de l'image vers Docker Hub ===" -ForegroundColor Cyan
$confirm = Read-Host "Voulez-vous pousser l'image vers Docker Hub? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o" -and $confirm -ne "Y" -and $confirm -ne "y") {
    Write-Host "Poussage annulé. L'image est construite localement." -ForegroundColor Yellow
    Write-Host "Image locale: $fullImageName" -ForegroundColor Gray
    exit 0
}

Write-Host "`n📤 Poussage de l'image..." -ForegroundColor Yellow
docker push $fullImageName

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Image poussée avec succès vers Docker Hub" -ForegroundColor Green
    Write-Host "`n=== Image disponible sur Docker Hub ===" -ForegroundColor Cyan
    Write-Host "   $fullImageName" -ForegroundColor Green
    Write-Host "`nVous pouvez maintenant utiliser cette image dans docker-compose.hub.yml" -ForegroundColor Yellow
} else {
    Write-Host "❌ Erreur lors du poussage de l'image" -ForegroundColor Red
    exit 1
}


# Script complet pour construire et pousser toutes les images Docker vers Docker Hub
# Usage: .\build-and-push-all.ps1 [DOCKER_USERNAME]
# Si DOCKER_USERNAME n'est pas fourni, il sera demandé

param(
    [string]$DOCKER_USERNAME = "",
    [string]$DOCKER_PASSWORD = "",
    [string]$IMAGE_PREFIX = "wq-microservice"
)

# Configuration
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

Write-Host "=== Script de Build et Push Docker Hub ===" -ForegroundColor Cyan
Write-Host "Ce script va construire et pousser TOUTES les images, y compris:" -ForegroundColor Yellow
Write-Host "  - Streamlit Application (Port 8501)" -ForegroundColor Gray
Write-Host "  - Tous les microservices (ports 8001-8008)" -ForegroundColor Gray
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

# Définir tous les services avec leurs chemins de build
# NOTE: Le premier service est l'application Streamlit principale (port 8501)
$services = @(
    @{
        name = "streamlit-app"
        displayName = "Streamlit Application (Port 8501)"
        buildContext = "."
        dockerfile = "Dockerfile"
        imageName = "${IMAGE_PREFIX}-streamlit"
        port = "8501"
    },
    @{
        name = "data-simulation"
        displayName = "Data Simulation Service"
        buildContext = "./services/data-simulation"
        dockerfile = "Dockerfile"
        imageName = "${IMAGE_PREFIX}-data-simulation"
        port = "8001"
    },
    @{
        name = "incident-manager"
        displayName = "Incident Manager Service"
        buildContext = "./services/incident-manager"
        dockerfile = "Dockerfile"
        imageName = "${IMAGE_PREFIX}-incident-manager"
        port = "8003"
    },
    @{
        name = "citizen-notifier"
        displayName = "Citizen Notifier Service"
        buildContext = "./services/citizen-notifier"
        dockerfile = "Dockerfile"
        imageName = "${IMAGE_PREFIX}-citizen-notifier"
        port = "8004"
    },
    @{
        name = "prediction"
        displayName = "Prediction Service"
        buildContext = "./services/prediction"
        dockerfile = "Dockerfile"
        imageName = "${IMAGE_PREFIX}-prediction"
        port = "8002"
    },
    @{
        name = "clerk-auth"
        displayName = "Clerk Auth Service"
        buildContext = "./services/clerk-auth"
        dockerfile = "Dockerfile"
        imageName = "${IMAGE_PREFIX}-clerk-auth"
        port = "8005"
    },
    @{
        name = "quality-analysis"
        displayName = "Quality Analysis Service"
        buildContext = "./services/quality-analysis"
        dockerfile = "Dockerfile"
        imageName = "${IMAGE_PREFIX}-quality-analysis"
        port = "8008"
    }
)

Write-Host "`n=== Construction des images Docker ===" -ForegroundColor Cyan
$builtImages = @()

foreach ($service in $services) {
    $serviceName = $service.name
    $displayName = $service.displayName
    $buildContext = $service.buildContext
    $dockerfile = $service.dockerfile
    $imageName = $service.imageName
    $fullImageName = "${DOCKER_USERNAME}/${imageName}:latest"
    
    Write-Host "`n📦 Construction: $displayName" -ForegroundColor Yellow
    Write-Host "   Contexte: $buildContext" -ForegroundColor Gray
    Write-Host "   Dockerfile: $dockerfile" -ForegroundColor Gray
    Write-Host "   Image: $fullImageName" -ForegroundColor Gray
    
    # Construire l'image
    docker build -f "$buildContext/$dockerfile" -t $fullImageName $buildContext
    
    if ($LASTEXITCODE -eq 0) {
        $builtImages += @{
            service = $serviceName
            image = $fullImageName
            displayName = $displayName
        }
        Write-Host "   ✅ Image construite avec succès" -ForegroundColor Green
    } else {
        Write-Host "   ❌ Erreur lors de la construction" -ForegroundColor Red
    }
}

if ($builtImages.Count -eq 0) {
    Write-Host "`n❌ Aucune image n'a été construite avec succès" -ForegroundColor Red
    exit 1
}

Write-Host "`n=== Résumé des images construites ===" -ForegroundColor Cyan
foreach ($img in $builtImages) {
    Write-Host "  ✅ $($img.displayName): $($img.image)" -ForegroundColor Green
}

# Demander confirmation avant de pousser
Write-Host "`n=== Poussage des images vers Docker Hub ===" -ForegroundColor Cyan
$confirm = Read-Host "Voulez-vous pousser les images vers Docker Hub? (O/N)"
if ($confirm -ne "O" -and $confirm -ne "o" -and $confirm -ne "Y" -and $confirm -ne "y") {
    Write-Host "Poussage annulé. Les images sont construites localement." -ForegroundColor Yellow
    exit 0
}

$successCount = 0
foreach ($img in $builtImages) {
    Write-Host "`n📤 Poussage: $($img.displayName)" -ForegroundColor Yellow
    Write-Host "   Image: $($img.image)" -ForegroundColor Gray
    
    docker push $img.image
    
    if ($LASTEXITCODE -eq 0) {
        $successCount++
        Write-Host "   ✅ Image poussée avec succès" -ForegroundColor Green
    } else {
        Write-Host "   ❌ Erreur lors du poussage" -ForegroundColor Red
    }
}

Write-Host "`n=== Terminé ===" -ForegroundColor Cyan
Write-Host "Images construites: $($builtImages.Count)" -ForegroundColor $(if ($builtImages.Count -eq $services.Count) { "Green" } else { "Yellow" })
Write-Host "Images poussées: $successCount/$($builtImages.Count)" -ForegroundColor $(if ($successCount -eq $builtImages.Count) { "Green" } else { "Yellow" })

Write-Host "`n=== Informations pour docker-compose ===" -ForegroundColor Cyan
Write-Host "Nom d'utilisateur Docker Hub: $DOCKER_USERNAME" -ForegroundColor Gray
Write-Host "Préfixe des images: $IMAGE_PREFIX" -ForegroundColor Gray
Write-Host "`nVous pouvez maintenant utiliser docker-compose.hub.yml avec ces images:" -ForegroundColor Green
foreach ($img in $builtImages) {
    Write-Host "  - $($img.image)" -ForegroundColor Gray
}


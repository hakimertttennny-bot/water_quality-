# Script pour pousser les images Docker vers Docker Hub
# Usage: .\push-images-to-dockerhub.ps1

$DOCKER_USERNAME = "rydr517"
$DOCKER_PASSWORD = "mohamed@012"
$DOCKER_EMAIL = "hakimertttnnny@gmail.com"

Write-Host "=== Connexion à Docker Hub ===" -ForegroundColor Cyan
echo $DOCKER_PASSWORD | docker login --username $DOCKER_USERNAME --password-stdin
if ($LASTEXITCODE -ne 0) {
    Write-Host "Erreur lors de la connexion à Docker Hub" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Connecté à Docker Hub" -ForegroundColor Green

Write-Host "`n=== Identification des images Docker construites ===" -ForegroundColor Cyan

# S'assurer qu'on est dans le bon répertoire (où se trouve docker-compose.microservices.yml)
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (Test-Path "$scriptDir\docker-compose.microservices.yml") {
    Set-Location $scriptDir
} else {
    Write-Host "⚠️  docker-compose.microservices.yml non trouvé dans $scriptDir" -ForegroundColor Yellow
    Write-Host "Assurez-vous d'exécuter le script depuis le répertoire 'water'" -ForegroundColor Yellow
}

# Obtenir le nom du projet (nom du dossier parent, ou utiliser le nom par défaut)
$projectName = (Get-Item (Split-Path -Parent $scriptDir)).Name.ToLower().Replace(' ', '-').Replace('_', '-')
if ([string]::IsNullOrWhiteSpace($projectName)) {
    $projectName = "water"
}
Write-Host "Nom du projet détecté: $projectName" -ForegroundColor Gray
Write-Host "Répertoire de travail: $(Get-Location)" -ForegroundColor Gray

# Définir les services et leurs noms d'images correspondants
$services = @(
    @{service="data-simulation"; imageName="water-prediction-data-simulation"},
    @{service="citizen-notifier"; imageName="water-prediction-citizen-notifier"},
    @{service="incident-manager"; imageName="water-prediction-incident-manager"},
    @{service="prediction"; imageName="water-prediction-prediction"},
    @{service="clerk-auth"; imageName="water-prediction-clerk-auth"},
    @{service="quality-analysis"; imageName="water-prediction-quality-analysis"}
)

$taggedImages = @()

foreach ($service in $services) {
    $serviceName = $service.service
    $imageName = $service.imageName
    
    # Essayer plusieurs formats de noms d'images possibles
    $possibleImageNames = @(
        "water-${serviceName}:latest",
        "water_${serviceName}:latest",
        "${projectName}_${serviceName}:latest",
        "${projectName}-${serviceName}:latest",
        "water_quality-_${serviceName}:latest",
        "water_quality-${serviceName}:latest",
        "${serviceName}:latest"
    )
    
    $currentImageName = $null
    
    # Chercher l'image dans la liste des images Docker
    $allImages = docker images --format "{{.Repository}}:{{.Tag}}"
    foreach ($possibleName in $possibleImageNames) {
        $found = $allImages | Where-Object { $_ -eq $possibleName } | Select-Object -First 1
        if ($found) {
            $currentImageName = $found
            break
        }
    }
    
    # Si toujours pas trouvé, chercher par pattern
    if (-not $currentImageName) {
        $found = $allImages | Where-Object { $_ -like "*${serviceName}*" -and $_ -notlike "*${DOCKER_USERNAME}*" } | Select-Object -First 1
        if ($found) {
            $currentImageName = $found
        }
    }
    
    if (-not $currentImageName) {
        Write-Host "`n❌ Service: $serviceName - Image non trouvée" -ForegroundColor Red
        Write-Host "   Images disponibles:" -ForegroundColor Gray
        $allImages | Where-Object { $_ -like "*${serviceName}*" } | ForEach-Object { Write-Host "     $_" -ForegroundColor Gray }
        continue
    }
    
    $targetImageName = "${DOCKER_USERNAME}/${imageName}:latest"
    
    Write-Host "`nService: $serviceName" -ForegroundColor Yellow
    Write-Host "  Image source: $currentImageName" -ForegroundColor Gray
    Write-Host "  Image cible: $targetImageName" -ForegroundColor Gray
    
    # Taguer l'image
    Write-Host "  Tagging..." -ForegroundColor Cyan
    docker tag $currentImageName $targetImageName
    if ($LASTEXITCODE -eq 0) {
        $taggedImages += $targetImageName
        Write-Host "  ✅ Image taggée avec succès" -ForegroundColor Green
    } else {
        Write-Host "  ❌ Erreur lors du tagging" -ForegroundColor Red
    }
}

if ($taggedImages.Count -eq 0) {
    Write-Host "`n⚠️  Aucune image à pousser. Assurez-vous d'avoir construit les images avec:" -ForegroundColor Yellow
    Write-Host "   docker-compose -f docker-compose.microservices.yml build" -ForegroundColor Cyan
    exit 1
}

Write-Host "`n=== Poussage des images vers Docker Hub ===" -ForegroundColor Cyan

$successCount = 0
foreach ($image in $taggedImages) {
    Write-Host "`nPoussage de $image..." -ForegroundColor Yellow
    docker push $image
    if ($LASTEXITCODE -eq 0) {
        $successCount++
        Write-Host "✅ $image poussée avec succès" -ForegroundColor Green
    } else {
        Write-Host "❌ Erreur lors du poussage de $image" -ForegroundColor Red
    }
}

Write-Host "`n=== Terminé ===" -ForegroundColor Cyan
Write-Host "Images poussées avec succès: $successCount/$($taggedImages.Count)" -ForegroundColor $(if ($successCount -eq $taggedImages.Count) { "Green" } else { "Yellow" })


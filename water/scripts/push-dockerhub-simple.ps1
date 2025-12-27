# Script simplifié pour construire et pousser les images Docker Hub
# Usage: .\scripts\push-dockerhub-simple.ps1

$DOCKER_HUB_USERNAME = "rydr517"

Write-Host "=== Push des Images vers Docker Hub ===" -ForegroundColor Cyan
Write-Host ""

# Vérifier que Docker est démarré
try {
    docker ps | Out-Null
} catch {
    Write-Host "✗ Docker n'est pas démarré. Veuillez démarrer Docker Desktop." -ForegroundColor Red
    exit 1
}

# Se connecter à Docker Hub
Write-Host "Connexion à Docker Hub..." -ForegroundColor Yellow
docker login -u $DOCKER_HUB_USERNAME
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Erreur lors de la connexion à Docker Hub" -ForegroundColor Red
    exit 1
}

# Changer vers le répertoire water
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$waterDir = Split-Path -Parent $scriptDir
Push-Location $waterDir

$dateTag = Get-Date -Format "yyyyMMdd"

# 1. Streamlit App
Write-Host ""
Write-Host "=== 1/5: Streamlit App ===" -ForegroundColor Cyan
docker build -t "$DOCKER_HUB_USERNAME/water-prediction-streamlit:latest" -f Dockerfile .
docker tag "$DOCKER_HUB_USERNAME/water-prediction-streamlit:latest" "$DOCKER_HUB_USERNAME/water-prediction-streamlit:$dateTag"
docker push "$DOCKER_HUB_USERNAME/water-prediction-streamlit:latest"
docker push "$DOCKER_HUB_USERNAME/water-prediction-streamlit:$dateTag"

# 2. Data Simulation Service
Write-Host ""
Write-Host "=== 2/5: Data Simulation Service ===" -ForegroundColor Cyan
Set-Location services/data-simulation
docker build -t "$DOCKER_HUB_USERNAME/water-prediction-data-simulation:latest" -f Dockerfile .
docker tag "$DOCKER_HUB_USERNAME/water-prediction-data-simulation:latest" "$DOCKER_HUB_USERNAME/water-prediction-data-simulation:$dateTag"
docker push "$DOCKER_HUB_USERNAME/water-prediction-data-simulation:latest"
docker push "$DOCKER_HUB_USERNAME/water-prediction-data-simulation:$dateTag"
Set-Location ../..

# 3. Incident Manager Service
Write-Host ""
Write-Host "=== 3/5: Incident Manager Service ===" -ForegroundColor Cyan
Set-Location services/incident-manager
docker build -t "$DOCKER_HUB_USERNAME/water-prediction-incident-manager:latest" -f Dockerfile .
docker tag "$DOCKER_HUB_USERNAME/water-prediction-incident-manager:latest" "$DOCKER_HUB_USERNAME/water-prediction-incident-manager:$dateTag"
docker push "$DOCKER_HUB_USERNAME/water-prediction-incident-manager:latest"
docker push "$DOCKER_HUB_USERNAME/water-prediction-incident-manager:$dateTag"
Set-Location ../..

# 4. Citizen Notifier Service
Write-Host ""
Write-Host "=== 4/5: Citizen Notifier Service ===" -ForegroundColor Cyan
Set-Location services/citizen-notifier
docker build -t "$DOCKER_HUB_USERNAME/water-prediction-citizen-notifier:latest" -f Dockerfile .
docker tag "$DOCKER_HUB_USERNAME/water-prediction-citizen-notifier:latest" "$DOCKER_HUB_USERNAME/water-prediction-citizen-notifier:$dateTag"
docker push "$DOCKER_HUB_USERNAME/water-prediction-citizen-notifier:latest"
docker push "$DOCKER_HUB_USERNAME/water-prediction-citizen-notifier:$dateTag"
Set-Location ../..

# 5. Kafka Consumer Service
Write-Host ""
Write-Host "=== 5/5: Kafka Consumer Service ===" -ForegroundColor Cyan
Set-Location services/kafka-consumer
docker build -t "$DOCKER_HUB_USERNAME/water-prediction-kafka-consumer:latest" -f Dockerfile .
docker tag "$DOCKER_HUB_USERNAME/water-prediction-kafka-consumer:latest" "$DOCKER_HUB_USERNAME/water-prediction-kafka-consumer:$dateTag"
docker push "$DOCKER_HUB_USERNAME/water-prediction-kafka-consumer:latest"
docker push "$DOCKER_HUB_USERNAME/water-prediction-kafka-consumer:$dateTag"
Set-Location ../..

Pop-Location

Write-Host ""
Write-Host "=== Terminé ===" -ForegroundColor Green
Write-Host ""
Write-Host "Toutes les images ont été poussées avec succès!" -ForegroundColor Green
Write-Host ""
Write-Host "Vérifiez vos images sur:" -ForegroundColor Cyan
Write-Host "https://hub.docker.com/u/$DOCKER_HUB_USERNAME/repositories" -ForegroundColor White



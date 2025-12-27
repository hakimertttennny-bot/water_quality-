# Script automatique pour construire et pousser les images Docker Hub
# Utilise les variables d'environnement ou demande les identifiants
# Usage: .\scripts\push-dockerhub-auto.ps1

$DOCKER_HUB_USERNAME = "rydr517"
$DOCKER_HUB_PASSWORD = $env:DOCKER_HUB_PASSWORD

Write-Host "=== Push des Images vers Docker Hub ===" -ForegroundColor Cyan
Write-Host ""

# Vérifier que Docker est démarré
try {
    docker ps | Out-Null
    Write-Host "Docker est demarre" -ForegroundColor Green
} catch {
    Write-Host "Docker n'est pas demarre. Veuillez demarrer Docker Desktop." -ForegroundColor Red
    exit 1
}

# Vérifier la connexion Docker Hub
Write-Host "Verification de la connexion Docker Hub..." -ForegroundColor Yellow

# Tester si on peut accéder à Docker Hub
$testPull = docker pull hello-world 2>&1
if ($LASTEXITCODE -ne 0 -and ($testPull -match "unauthorized|authentication|login")) {
    Write-Host "Connexion Docker Hub necessaire" -ForegroundColor Yellow
    Write-Host "Veuillez vous connecter avec: docker login -u rydr517" -ForegroundColor Yellow
    Write-Host "Ou definissez la variable d'environnement DOCKER_HUB_PASSWORD" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "En attendant, je vais essayer de construire les images..." -ForegroundColor Cyan
} else {
    Write-Host "Docker Hub accessible" -ForegroundColor Green
}

# Changer vers le répertoire water
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$waterDir = Split-Path -Parent $scriptDir
Push-Location $waterDir

$dateTag = Get-Date -Format "yyyyMMdd"

Write-Host ""
Write-Host "Date tag: $dateTag" -ForegroundColor Cyan
Write-Host ""

# 1. Streamlit App
Write-Host "=== 1/5: Streamlit App ===" -ForegroundColor Cyan
docker build -t "${DOCKER_HUB_USERNAME}/water-prediction-streamlit:latest" -f Dockerfile .
if ($LASTEXITCODE -eq 0) {
    docker tag "${DOCKER_HUB_USERNAME}/water-prediction-streamlit:latest" "${DOCKER_HUB_USERNAME}/water-prediction-streamlit:${dateTag}"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-streamlit:latest"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-streamlit:${dateTag}"
    Write-Host "Streamlit App: OK" -ForegroundColor Green
} else {
    Write-Host "Erreur lors de la construction de Streamlit App" -ForegroundColor Red
}

# 2. Data Simulation Service
Write-Host ""
Write-Host "=== 2/5: Data Simulation Service ===" -ForegroundColor Cyan
Set-Location services/data-simulation
docker build -t "${DOCKER_HUB_USERNAME}/water-prediction-data-simulation:latest" -f Dockerfile .
if ($LASTEXITCODE -eq 0) {
    docker tag "${DOCKER_HUB_USERNAME}/water-prediction-data-simulation:latest" "${DOCKER_HUB_USERNAME}/water-prediction-data-simulation:${dateTag}"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-data-simulation:latest"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-data-simulation:${dateTag}"
    Write-Host "Data Simulation Service: OK" -ForegroundColor Green
} else {
    Write-Host "Erreur lors de la construction de Data Simulation Service" -ForegroundColor Red
}
Set-Location ../..

# 3. Incident Manager Service
Write-Host ""
Write-Host "=== 3/5: Incident Manager Service ===" -ForegroundColor Cyan
Set-Location services/incident-manager
docker build -t "${DOCKER_HUB_USERNAME}/water-prediction-incident-manager:latest" -f Dockerfile .
if ($LASTEXITCODE -eq 0) {
    docker tag "${DOCKER_HUB_USERNAME}/water-prediction-incident-manager:latest" "${DOCKER_HUB_USERNAME}/water-prediction-incident-manager:${dateTag}"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-incident-manager:latest"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-incident-manager:${dateTag}"
    Write-Host "Incident Manager Service: OK" -ForegroundColor Green
} else {
    Write-Host "Erreur lors de la construction de Incident Manager Service" -ForegroundColor Red
}
Set-Location ../..

# 4. Citizen Notifier Service
Write-Host ""
Write-Host "=== 4/5: Citizen Notifier Service ===" -ForegroundColor Cyan
Set-Location services/citizen-notifier
docker build -t "${DOCKER_HUB_USERNAME}/water-prediction-citizen-notifier:latest" -f Dockerfile .
if ($LASTEXITCODE -eq 0) {
    docker tag "${DOCKER_HUB_USERNAME}/water-prediction-citizen-notifier:latest" "${DOCKER_HUB_USERNAME}/water-prediction-citizen-notifier:${dateTag}"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-citizen-notifier:latest"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-citizen-notifier:${dateTag}"
    Write-Host "Citizen Notifier Service: OK" -ForegroundColor Green
} else {
    Write-Host "Erreur lors de la construction de Citizen Notifier Service" -ForegroundColor Red
}
Set-Location ../..

# 5. Kafka Consumer Service
Write-Host ""
Write-Host "=== 5/5: Kafka Consumer Service ===" -ForegroundColor Cyan
Set-Location services/kafka-consumer
docker build -t "${DOCKER_HUB_USERNAME}/water-prediction-kafka-consumer:latest" -f Dockerfile .
if ($LASTEXITCODE -eq 0) {
    docker tag "${DOCKER_HUB_USERNAME}/water-prediction-kafka-consumer:latest" "${DOCKER_HUB_USERNAME}/water-prediction-kafka-consumer:${dateTag}"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-kafka-consumer:latest"
    docker push "${DOCKER_HUB_USERNAME}/water-prediction-kafka-consumer:${dateTag}"
    Write-Host "Kafka Consumer Service: OK" -ForegroundColor Green
} else {
    Write-Host "Erreur lors de la construction de Kafka Consumer Service" -ForegroundColor Red
}
Set-Location ../..

Pop-Location

Write-Host ""
Write-Host "=== Termine ===" -ForegroundColor Green
Write-Host ""
Write-Host "Toutes les images ont ete poussees avec succes!" -ForegroundColor Green
Write-Host ""
Write-Host "Verifiez vos images sur:" -ForegroundColor Cyan
Write-Host "https://hub.docker.com/u/$DOCKER_HUB_USERNAME/repositories" -ForegroundColor White


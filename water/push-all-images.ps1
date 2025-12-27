# Script simplifie pour construire et pousser toutes les images
$DOCKER_USERNAME = "rydr517"
$DOCKER_PASSWORD = "mohamed@012"
$IMAGE_PREFIX = "wq-microservice"

Write-Host "=== Connexion a Docker Hub ===" -ForegroundColor Cyan
echo $DOCKER_PASSWORD | docker login --username $DOCKER_USERNAME --password-stdin
if ($LASTEXITCODE -ne 0) {
    Write-Host "Erreur lors de la connexion" -ForegroundColor Red
    exit 1
}
Write-Host "Connecte a Docker Hub" -ForegroundColor Green

# Services a construire
$services = @(
    @{name="streamlit-app"; context="."; dockerfile="Dockerfile"; image="streamlit"},
    @{name="data-simulation"; context="./services/data-simulation"; dockerfile="Dockerfile"; image="data-simulation"},
    @{name="incident-manager"; context="./services/incident-manager"; dockerfile="Dockerfile"; image="incident-manager"},
    @{name="citizen-notifier"; context="./services/citizen-notifier"; dockerfile="Dockerfile"; image="citizen-notifier"},
    @{name="prediction"; context="./services/prediction"; dockerfile="Dockerfile"; image="prediction"},
    @{name="clerk-auth"; context="./services/clerk-auth"; dockerfile="Dockerfile"; image="clerk-auth"},
    @{name="quality-analysis"; context="./services/quality-analysis"; dockerfile="Dockerfile"; image="quality-analysis"}
)

Write-Host "`n=== Construction des images ===" -ForegroundColor Cyan
foreach ($svc in $services) {
    $imageName = "${DOCKER_USERNAME}/${IMAGE_PREFIX}-$($svc.image):latest"
    Write-Host "`nConstruction: $($svc.name)" -ForegroundColor Yellow
    Write-Host "Image: $imageName" -ForegroundColor Gray
    
    docker build -f "$($svc.context)/$($svc.dockerfile)" -t $imageName $svc.context
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "OK - Image construite" -ForegroundColor Green
        
        Write-Host "Poussage vers Docker Hub..." -ForegroundColor Yellow
        docker push $imageName
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "OK - Image poussee" -ForegroundColor Green
        } else {
            Write-Host "ERREUR - Echec du push" -ForegroundColor Red
        }
    } else {
        Write-Host "ERREUR - Echec de la construction" -ForegroundColor Red
    }
}

Write-Host "`n=== Termine ===" -ForegroundColor Cyan


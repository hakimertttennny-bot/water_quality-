# Script pour nettoyer les repos Docker Hub et pousser les nouvelles images
# Usage: .\scripts\clean-and-push-dockerhub.ps1

$DOCKER_HUB_USERNAME = "rydr517"
$DOCKER_HUB_PASSWORD = ""  # Sera demandé interactivement ou via variable d'environnement

# Liste des images à nettoyer et pousser
$IMAGES = @(
    @{name="water-prediction-streamlit"; dockerfile="Dockerfile"; context="."},
    @{name="water-prediction-data-simulation"; dockerfile="Dockerfile"; context="./services/data-simulation"},
    @{name="water-prediction-incident-manager"; dockerfile="Dockerfile"; context="./services/incident-manager"},
    @{name="water-prediction-citizen-notifier"; dockerfile="Dockerfile"; context="./services/citizen-notifier"},
    @{name="water-prediction-kafka-consumer"; dockerfile="Dockerfile"; context="./services/kafka-consumer"}
)

Write-Host "=== Nettoyage et Push Docker Hub ===" -ForegroundColor Cyan
Write-Host ""

# Demander le mot de passe Docker Hub si non fourni
if (-not $DOCKER_HUB_PASSWORD) {
    $DOCKER_HUB_PASSWORD = Read-Host "Entrez votre mot de passe Docker Hub (ou token)" -AsSecureString
    $DOCKER_HUB_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($DOCKER_HUB_PASSWORD)
    )
}

# Fonction pour supprimer une image Docker Hub via l'API
function Remove-DockerHubImage {
    param(
        [string]$ImageName,
        [string]$Username,
        [string]$Password
    )
    
    Write-Host "Suppression de l'image: $ImageName" -ForegroundColor Yellow
    
    # Encoder les credentials en base64
    $base64AuthInfo = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("${Username}:${Password}"))
    
    try {
        # Obtenir la liste des tags de l'image
        $headers = @{
            Authorization = "Basic $base64AuthInfo"
        }
        
        $tagsUrl = "https://hub.docker.com/v2/repositories/${Username}/${ImageName}/tags/"
        $response = Invoke-RestMethod -Uri $tagsUrl -Method Get -Headers $headers
        
        if ($response.results.Count -eq 0) {
            Write-Host "  Aucun tag trouvé pour $ImageName" -ForegroundColor Gray
            return
        }
        
        # Supprimer chaque tag
        foreach ($tag in $response.results) {
            $deleteUrl = "https://hub.docker.com/v2/repositories/${Username}/${ImageName}/tags/${tag.name}/"
            try {
                Invoke-RestMethod -Uri $deleteUrl -Method Delete -Headers $headers
                Write-Host "  Tag '${tag.name}' supprime" -ForegroundColor Green
            } catch {
                Write-Host "  Erreur lors de la suppression du tag '${tag.name}': $_" -ForegroundColor Red
            }
        }
        
        # Essayer de supprimer le repository (nécessite souvent d'être vide)
        $repoDeleteUrl = "https://hub.docker.com/v2/repositories/${Username}/${ImageName}/"
        try {
            Invoke-RestMethod -Uri $repoDeleteUrl -Method Delete -Headers $headers
            Write-Host "  Repository $ImageName supprime" -ForegroundColor Green
        } catch {
            Write-Host "  Repository $ImageName ne peut pas etre supprime (peut necessiter suppression manuelle)" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "  ✗ Erreur lors de la suppression: $_" -ForegroundColor Red
    }
}

# Fonction pour construire et pousser une image
function Build-AndPush-Image {
    param(
        [string]$ImageName,
        [string]$Dockerfile,
        [string]$Context,
        [string]$Username
    )
    
    $fullImageName = "${Username}/${ImageName}"
    $dockerfilePath = if ($Context -eq ".") { $Dockerfile } else { Join-Path $Context $Dockerfile }
    
    Write-Host ""
    Write-Host "=== Construction et Push: $fullImageName ===" -ForegroundColor Cyan
    
    # Vérifier que le Dockerfile existe
    if (-not (Test-Path $dockerfilePath)) {
        Write-Host "Dockerfile introuvable: $dockerfilePath" -ForegroundColor Red
        return $false
    }
    
    try {
        # Construire l'image
        Write-Host "Construction de l'image..." -ForegroundColor Yellow
        docker build -t "${fullImageName}:latest" -f $dockerfilePath $Context
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Erreur lors de la construction" -ForegroundColor Red
            return $false
        }
        
        # Créer aussi un tag avec la date
        $dateTag = (Get-Date -Format "yyyyMMdd")
        docker tag "${fullImageName}:latest" "${fullImageName}:${dateTag}"
        
        # Se connecter à Docker Hub
        Write-Host "Connexion à Docker Hub..." -ForegroundColor Yellow
        echo $DOCKER_HUB_PASSWORD | docker login -u $Username --password-stdin
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Erreur lors de la connexion a Docker Hub" -ForegroundColor Red
            return $false
        }
        
        # Pousser les images
        Write-Host "Push de l'image latest..." -ForegroundColor Yellow
        docker push "${fullImageName}:latest"
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Erreur lors du push latest" -ForegroundColor Red
            return $false
        }
        
        Write-Host "Push de l'image $dateTag..." -ForegroundColor Yellow
        docker push "${fullImageName}:${dateTag}"
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Erreur lors du push $dateTag" -ForegroundColor Red
            return $false
        }
        
        Write-Host "Image $fullImageName poussee avec succes" -ForegroundColor Green
        return $true
    } catch {
        Write-Host "Erreur: $_" -ForegroundColor Red
        return $false
    }
}

# Étape 1: Supprimer les anciennes images
Write-Host "=== ÉTAPE 1: Suppression des anciennes images Docker Hub ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "ATTENTION: Cette opération va supprimer toutes les images Docker Hub!" -ForegroundColor Yellow
$confirm = Read-Host "Voulez-vous continuer? (O/N)"

if ($confirm -eq "O" -or $confirm -eq "o" -or $confirm -eq "Y" -or $confirm -eq "y") {
    foreach ($image in $IMAGES) {
        Remove-DockerHubImage -ImageName $image.name -Username $DOCKER_HUB_USERNAME -Password $DOCKER_HUB_PASSWORD
    }
} else {
    Write-Host "Suppression annulée" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=== ÉTAPE 2: Construction et Push des nouvelles images ===" -ForegroundColor Cyan

# Changer vers le répertoire water
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$waterDir = Split-Path -Parent $scriptDir
Push-Location $waterDir

foreach ($image in $IMAGES) {
    Build-AndPush-Image -ImageName $image.name -Dockerfile $image.dockerfile -Context $image.context -Username $DOCKER_HUB_USERNAME
}

Pop-Location

Write-Host ""
Write-Host "=== Terminé ===" -ForegroundColor Green
Write-Host ""
Write-Host "Pour vérifier vos images sur Docker Hub:" -ForegroundColor Cyan
Write-Host "https://hub.docker.com/u/$DOCKER_HUB_USERNAME" -ForegroundColor White


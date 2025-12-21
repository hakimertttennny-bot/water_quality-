# Prediction Service

Microservice indépendant pour la prédiction de la qualité de l'eau.

## Description

Ce service gère les prédictions de qualité d'eau en utilisant des modèles de machine learning entraînés. Il fournit une API REST pour prédire si l'eau est potable ou non à partir de paramètres physico-chimiques.

## Endpoints

- `GET /` - Informations du service
- `GET /health` - Health check (vérifie si les modèles sont chargés)
- `POST /api/predict` - Prédire la qualité d'eau pour un échantillon
- `POST /api/predict/batch` - Prédire la qualité d'eau pour plusieurs échantillons en lot
- `GET /docs` - Documentation Swagger

## Lancer le service

### Localement

```bash
# Depuis le dossier du service
cd services/prediction
python main.py
```

### Avec Docker

```bash
# Construire l'image
docker build -t prediction-service .

# Lancer le conteneur
docker run -p 8002:8002 \
  -v /chemin/vers/models:/app/models \
  prediction-service
```

**Note:** Les modèles doivent être accessibles. Vous pouvez soit:
- Les copier dans le conteneur lors du build
- Les monter comme volume lors du run
- Utiliser la variable d'environnement `MODELS_PATH` pour spécifier le chemin

## Variables d'environnement

- `PORT` - Port du service (défaut: 8002)
- `MODELS_PATH` - Chemin vers le dossier des modèles (défaut: ../../models)

## Exemple d'utilisation

### Prédiction simple

```bash
curl -X POST "http://localhost:8002/api/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "ph": 7.0,
    "hardness": 200,
    "solids": 20000,
    "chloramines": 5,
    "sulfate": 300,
    "conductivity": 500,
    "organic_carbon": 10,
    "trihalomethanes": 80,
    "turbidity": 2.5
  }'
```

### Prédiction en lot

```bash
curl -X POST "http://localhost:8002/api/predict/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "samples": [
      {
        "ph": 7.0,
        "hardness": 200,
        "solids": 20000,
        "chloramines": 5,
        "sulfate": 300,
        "conductivity": 500,
        "organic_carbon": 10,
        "trihalomethanes": 80,
        "turbidity": 2.5
      },
      {
        "ph": 6.5,
        "hardness": 150,
        "solids": 15000,
        "chloramines": 4,
        "sulfate": 250,
        "conductivity": 400,
        "organic_carbon": 8,
        "trihalomethanes": 70,
        "turbidity": 2.0
      }
    ]
  }'
```

## Réponse de prédiction

```json
{
  "prediction": 1,
  "confidence": 95.5,
  "is_potable": true,
  "message": "L'eau est potable",
  "timestamp": "2025-12-21T19:42:00.000000"
}
```

- `prediction`: 0 (non-potable) ou 1 (potable)
- `confidence`: Niveau de confiance en pourcentage (0-100)
- `is_potable`: Booléen indiquant si l'eau est potable
- `message`: Message descriptif
- `timestamp`: Horodatage de la prédiction

## Modèles requis

Le service nécessite les fichiers suivants dans le dossier des modèles:
- `water_quality_model.pkl` - Modèle de prédiction
- `scaler.pkl` - Scaler pour la normalisation
- `imputer.pkl` - Imputer pour les valeurs manquantes

## Architecture

Ce service est complètement indépendant et ne dépend pas de la base de données. Il se concentre uniquement sur la prédiction. Les autres services peuvent appeler ce service pour obtenir des prédictions.


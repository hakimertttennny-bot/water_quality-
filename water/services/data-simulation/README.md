# Data Simulation Service

Microservice indépendant pour la simulation de données de qualité d'eau.

## Description

Ce service génère des données simulées de qualité d'eau avec possibilité de forcer des anomalies (eau non potable).

## Endpoints

- `GET /` - Informations du service
- `GET /health` - Health check
- `POST /api/simulate` - Simuler une donnée de qualité d'eau
- `GET /api/data` - Récupérer l'historique des données simulées
- `DELETE /api/data` - Vider le stockage
- `GET /docs` - Documentation Swagger

## Lancer le service

```bash
# Localement
python main.py

# Avec Docker
docker build -t data-simulation-service .
docker run -p 8001:8001 data-simulation-service
```

## Variables d'environnement

- `PORT` - Port du service (défaut: 8001)


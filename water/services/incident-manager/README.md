# Incident Manager Service

Microservice indépendant pour la gestion des incidents liés à la qualité de l'eau.

## Description

Ce service gère la création, la mise à jour et le suivi des incidents liés à la qualité de l'eau dans différentes zones.

## Endpoints

- `GET /` - Informations du service
- `GET /health` - Health check
- `POST /api/incidents` - Créer un nouvel incident
- `GET /api/incidents` - Récupérer la liste des incidents (filtrable)
- `GET /api/incidents/{incident_id}` - Récupérer un incident spécifique
- `PUT /api/incidents/{incident_id}` - Mettre à jour un incident
- `DELETE /api/incidents/{incident_id}` - Supprimer un incident
- `GET /docs` - Documentation Swagger

## Lancer le service

```bash
# Localement
python main.py

# Avec Docker
docker build -t incident-manager-service .
docker run -p 8003:8003 incident-manager-service
```

## Variables d'environnement

- `PORT` - Port du service (défaut: 8003)

## Format des incidents

Les incidents sont sauvegardés en JSON dans le répertoire `incident_reports/` avec le format:
- `incident_{incident_id}.json`


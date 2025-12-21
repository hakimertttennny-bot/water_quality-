# Citizen Notifier Service

Microservice indépendant pour l'envoi de notifications aux citoyens concernant la qualité de l'eau.

## Description

Ce service gère l'envoi de notifications aux citoyens concernant l'état de la qualité de l'eau dans différentes zones.

## Endpoints

- `GET /` - Informations du service
- `GET /health` - Health check
- `POST /api/notifications/send` - Envoyer une notification
- `GET /api/notifications` - Récupérer toutes les notifications
- `GET /api/notifications/{notification_id}` - Récupérer une notification spécifique
- `DELETE /api/notifications/{notification_id}` - Supprimer une notification
- `GET /docs` - Documentation Swagger

## Lancer le service

```bash
# Localement
python main.py

# Avec Docker
docker build -t citizen-notifier-service .
docker run -p 8004:8004 citizen-notifier-service
```

## Variables d'environnement

- `PORT` - Port du service (défaut: 8004)


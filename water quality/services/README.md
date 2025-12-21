# Architecture Microservices - Water Quality System

Ce répertoire contient les microservices indépendants du système de qualité d'eau.

## Structure des services

Chaque service est complètement indépendant et contient:
- `main.py` - Code principal du service (FastAPI)
- `requirements.txt` - Dépendances Python
- `Dockerfile` - Image Docker pour le service
- `README.md` - Documentation spécifique du service

## Services disponibles

### 1. Data Simulation Service (Port 8001)
Service de simulation de données de qualité d'eau.
- **Dossier:** `data-simulation/`
- **Documentation:** http://localhost:8001/docs

### 2. Citizen Notifier Service (Port 8004)
Service d'envoi de notifications aux citoyens.
- **Dossier:** `citizen-notifier/`
- **Documentation:** http://localhost:8004/docs

### 3. Incident Manager Service (Port 8003)
Service de gestion des incidents liés à la qualité de l'eau.
- **Dossier:** `incident-manager/`
- **Documentation:** http://localhost:8003/docs

## Lancer tous les services

### Avec Docker Compose

```bash
docker-compose -f docker-compose.microservices.yml up -d
```

### Individuellement (localement)

```bash
# Data Simulation Service
cd services/data-simulation
python main.py

# Citizen Notifier Service
cd services/citizen-notifier
python main.py

# Incident Manager Service
cd services/incident-manager
python main.py
```

### Individuellement (avec Docker)

```bash
# Data Simulation Service
cd services/data-simulation
docker build -t data-simulation-service .
docker run -p 8001:8001 data-simulation-service

# Citizen Notifier Service
cd services/citizen-notifier
docker build -t citizen-notifier-service .
docker run -p 8004:8004 citizen-notifier-service

# Incident Manager Service
cd services/incident-manager
docker build -t incident-manager-service .
docker run -p 8003:8003 incident-manager-service
```

## Communication entre services

Les services communiquent via des appels HTTP REST. Chaque service expose une API REST documentée avec Swagger.

### Exemple d'utilisation

1. **Simuler une donnée:**
```bash
curl -X POST "http://localhost:8001/api/simulate" \
  -H "Content-Type: application/json" \
  -d '{"include_anomaly": false, "zone_name": "Zone 1"}'
```

2. **Créer un incident:**
```bash
curl -X POST "http://localhost:8003/api/incidents" \
  -H "Content-Type: application/json" \
  -d '{"zone_name": "Zone 1", "description": "Qualité d'eau douteuse", "severity": "high"}'
```

3. **Envoyer une notification:**
```bash
curl -X POST "http://localhost:8004/api/notifications/send" \
  -H "Content-Type: application/json" \
  -d '{"zone_name": "Zone 1", "message": "Attention: qualité d'eau non potable détectée", "notification_type": "alert"}'
```

## Architecture

```
┌─────────────────┐
│  Data Simulation│  Port 8001
└────────┬────────┘
         │
┌────────┴────────┐
│ Incident Manager│  Port 8003
└────────┬────────┘
         │
┌────────┴────────┐
│Citizen Notifier │  Port 8004
└─────────────────┘
```

## Health Checks

Chaque service expose un endpoint `/health` pour vérifier son état:
- http://localhost:8001/health
- http://localhost:8003/health
- http://localhost:8004/health


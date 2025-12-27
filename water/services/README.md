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

### 4. Prediction Service (Port 8002)
Service de prédiction de la qualité de l'eau utilisant des modèles de machine learning.
- **Dossier:** `prediction/`
- **Documentation:** http://localhost:8002/docs

### 5. Clerk Authentication Service (Port 8005)
Service d'authentification et d'autorisation utilisant Clerk.
- **Dossier:** `clerk-auth/`
- **Documentation:** http://localhost:8005/docs

### 6. Kafka Consumer Service (Port 8006)
Service pour consommer les messages du topic Kafka `water-prediction`.
- **Dossier:** `kafka-consumer/`
- **Documentation:** http://localhost:8006/docs
- **Kafka Topic:** `water-prediction`
- **Kafka Bootstrap Servers:** `54.226.8.25:9092`

### 7. Data Acquisition Service (Port 8007)
Service d'acquisition de données de qualité d'eau depuis différentes sources (base de données, capteurs, APIs).
- **Dossier:** `data-acquisition/`
- **Documentation:** http://localhost:8007/docs

### 8. Quality Analysis Service (Port 8008)
Service d'analyse de qualité d'eau avec statistiques, détection d'anomalies et recommandations.
- **Dossier:** `quality-analysis/`
- **Documentation:** http://localhost:8008/docs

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

# Prediction Service
cd services/prediction
python main.py

# Clerk Auth Service
cd services/clerk-auth
export CLERK_PUBLISHABLE_KEY=pk_test_...
export CLERK_SECRET_KEY=sk_test_...
export CLERK_WEBHOOK_SECRET=whsec_...
python main.py

# Data Acquisition Service
cd services/data-acquisition
python main.py

# Quality Analysis Service
cd services/quality-analysis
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

# Prediction Service
cd services/prediction
docker build -t prediction-service .
docker run -p 8002:8002 -v /chemin/vers/models:/app/models prediction-service

# Clerk Auth Service
cd services/clerk-auth
docker build -t clerk-auth-service .
docker run -p 8005:8005 \
  -e CLERK_PUBLISHABLE_KEY=pk_test_... \
  -e CLERK_SECRET_KEY=sk_test_... \
  -e CLERK_WEBHOOK_SECRET=whsec_... \
  clerk-auth-service

# Data Acquisition Service
cd services/data-acquisition
docker build -t data-acquisition-service .
docker run -p 8007:8007 data-acquisition-service

# Quality Analysis Service
cd services/quality-analysis
docker build -t quality-analysis-service .
docker run -p 8008:8008 quality-analysis-service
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

4. **Prédire la qualité de l'eau:**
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

5. **Acquérir des données:**
```bash
curl -X GET "http://localhost:8007/api/acquire/database?zone_name=Zone%201&limit=50"
```

6. **Analyser la qualité:**
```bash
curl -X GET "http://localhost:8008/api/analyze/zone/Zone%201?days=30&include_anomalies=true"
```

## Architecture

```
┌─────────────────┐
│  Data Simulation│  Port 8001
└────────┬────────┘
         │
┌────────┴────────┐
│   Prediction    │  Port 8002
└────────┬────────┘
         │
┌────────┴────────┐
│ Incident Manager│  Port 8003
└────────┬────────┘
         │
┌────────┴────────┐
│Citizen Notifier │  Port 8004
└────────┬────────┘
         │
┌────────┴────────┐
│  Clerk Auth     │  Port 8005
└────────┬────────┘
         │
┌────────┴────────┐
│Data Acquisition │  Port 8007
└────────┬────────┘
         │
┌────────┴────────┐
│Quality Analysis │  Port 8008
└─────────────────┘
```

## Health Checks

Chaque service expose un endpoint `/health` pour vérifier son état:
- http://localhost:8001/health
- http://localhost:8002/health
- http://localhost:8003/health
- http://localhost:8004/health
- http://localhost:8005/health
- http://localhost:8006/health
- http://localhost:8007/health
- http://localhost:8008/health

## Authentification

Pour utiliser l'authentification Clerk dans vos appels API, ajoutez le header:

```
Authorization: Bearer <clerk_token>
```

Exemple:
```bash
curl -X POST "http://localhost:8002/api/predict" \
  -H "Authorization: Bearer your_clerk_token" \
  -H "Content-Type: application/json" \
  -d '{...}'
```

Pour vérifier un token:
```bash
curl -X POST "http://localhost:8005/api/auth/verify-token" \
  -H "Authorization: Bearer your_clerk_token"
```


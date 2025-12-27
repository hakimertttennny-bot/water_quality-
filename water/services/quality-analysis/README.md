# Quality Analysis Service

Microservice indépendant pour l'analyse de qualité d'eau avec statistiques et détection d'anomalies.

## Description

Ce service effectue des analyses approfondies de la qualité de l'eau:
- **Analyse statistique**: Moyenne, médiane, écart-type, quartiles pour chaque paramètre
- **Détection d'anomalies**: Identification des valeurs hors des plages optimales
- **Score de qualité global**: Calcul d'un score basé sur les statistiques et anomalies
- **Recommandations**: Suggestions d'actions correctives basées sur l'analyse

## Endpoints

- `GET /` - Informations du service
- `GET /health` - Health check
- `POST /api/analyze` - Analyser la qualité de l'eau
- `GET /api/analyze/zone/{zone_name}` - Analyser une zone spécifique
- `GET /docs` - Documentation Swagger

## Lancer le service

```bash
# Localement (depuis le dossier water/)
cd services/quality-analysis
python main.py

# Avec Docker Compose (depuis le dossier water/)
docker-compose up --build quality-analysis

# Ou démarrer tous les services
docker-compose up --build

# Avec Docker uniquement (depuis le dossier services/quality-analysis/)
docker build -t quality-analysis-service .
docker run -p 8008:8008 quality-analysis-service
```

## Variables d'environnement

- `PORT` - Port du service (défaut: 8008)
- `DB_HOST` - Hôte de la base de données (défaut: localhost)
- `DB_PORT` - Port de la base de données (défaut: 3306)
- `DB_USER` - Utilisateur de la base de données (défaut: root)
- `DB_PASSWORD` - Mot de passe de la base de données (défaut: rootpassword)
- `DB_NAME` - Nom de la base de données (défaut: water_quality_db)

## Exemples d'utilisation

### Analyser une zone spécifique
```bash
curl -X GET "http://localhost:8008/api/analyze/zone/Zone%201?days=30&include_anomalies=true"
```

### Analyser avec POST
```bash
curl -X POST "http://localhost:8008/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "zone_name": "Zone 1",
    "days": 7,
    "include_anomalies": true
  }'
```

## Paramètres analysés

- pH
- Hardness (Dureté)
- Solids (Solides)
- Chloramines
- Sulfate
- Conductivity (Conductivité)
- Organic_carbon (Carbone organique)
- Trihalomethanes
- Turbidity (Turbidité)

Chaque paramètre est comparé à sa plage optimale et des statistiques détaillées sont fournies.


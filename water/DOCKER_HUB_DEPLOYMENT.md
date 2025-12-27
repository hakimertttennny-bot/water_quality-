# Guide de Déploiement Docker Hub - Water Quality Microservices

Ce guide explique comment construire et pousser toutes les images Docker vers Docker Hub, puis les utiliser avec docker-compose.

## 📋 Prérequis

1. **Docker** installé et en cours d'exécution
2. **Compte Docker Hub** avec les credentials
3. **PowerShell** (sur Windows) ou **Bash** (sur Linux/Mac)

## 🚀 Étape 1: Construire et Pousser les Images

### Option A: Utiliser le script PowerShell (Recommandé)

```powershell
# Depuis le répertoire water/
.\build-and-push-all.ps1
```

Le script vous demandera:
- Votre nom d'utilisateur Docker Hub
- Votre mot de passe Docker Hub

### Option B: Utiliser le script avec paramètres

```powershell
.\build-and-push-all.ps1 -DOCKER_USERNAME "votre-username" -IMAGE_PREFIX "wq-microservice"
```

### Images qui seront construites et poussées:

1. **Streamlit Application (Port 8501)** → `votre-username/wq-microservice-streamlit:latest`
2. **Data Simulation Service (Port 8001)** → `votre-username/wq-microservice-data-simulation:latest`
3. **Prediction Service (Port 8002)** → `votre-username/wq-microservice-prediction:latest`
4. **Incident Manager Service (Port 8003)** → `votre-username/wq-microservice-incident-manager:latest`
5. **Citizen Notifier Service (Port 8004)** → `votre-username/wq-microservice-citizen-notifier:latest`
6. **Clerk Auth Service (Port 8005)** → `votre-username/wq-microservice-clerk-auth:latest`
7. **Quality Analysis Service (Port 8008)** → `votre-username/wq-microservice-quality-analysis:latest`

### Construire uniquement Streamlit

Si vous voulez construire et pousser uniquement l'application Streamlit:

```powershell
.\build-streamlit-only.ps1
```

## 🐳 Étape 2: Utiliser les Images Docker Hub

### Configuration des variables d'environnement

Créez un fichier `.env` dans le répertoire `water/` avec les variables suivantes:

```env
# Docker Hub Configuration
DOCKER_USERNAME=votre-username
IMAGE_PREFIX=wq-microservice

# Base de données MySQL
MYSQL_ROOT_PASSWORD=rootpassword
MYSQL_DATABASE=water_quality_db

# Clerk Authentication (optionnel)
CLERK_PUBLISHABLE_KEY=votre-clerk-publishable-key
CLERK_SECRET_KEY=votre-clerk-secret-key
CLERK_WEBHOOK_SECRET=votre-clerk-webhook-secret

# Kafka (optionnel)
KAFKA_BOOTSTRAP_SERVERS=54.226.8.25:9092
KAFKA_TOPIC=claims.WQD
```

### Lancer l'application avec Docker Compose

```bash
# Lancer tous les services
docker-compose -f docker-compose.hub.yml up -d

# Voir les logs
docker-compose -f docker-compose.hub.yml logs -f

# Arrêter tous les services
docker-compose -f docker-compose.hub.yml down

# Arrêter et supprimer les volumes
docker-compose -f docker-compose.hub.yml down -v
```

## 📊 Services Disponibles

Une fois lancés, les services seront disponibles sur:

| Service | Port | URL | Documentation |
|---------|------|-----|---------------|
| Streamlit App | 8501 | http://localhost:8501 | Interface principale |
| Data Simulation | 8001 | http://localhost:8001 | http://localhost:8001/docs |
| Prediction | 8002 | http://localhost:8002 | http://localhost:8002/docs |
| Incident Manager | 8003 | http://localhost:8003 | http://localhost:8003/docs |
| Citizen Notifier | 8004 | http://localhost:8004 | http://localhost:8004/docs |
| Clerk Auth | 8005 | http://localhost:8005 | http://localhost:8005/docs |
| Quality Analysis | 8008 | http://localhost:8008 | http://localhost:8008/docs |
| MySQL | 3306 | localhost:3306 | Base de données |

## 🔧 Personnalisation

### Changer le préfixe des images

Modifiez le paramètre `IMAGE_PREFIX` dans le script ou dans le fichier `.env`:

```powershell
.\build-and-push-all.ps1 -IMAGE_PREFIX "mon-prefixe-personnalise"
```

### Utiliser un tag différent de "latest"

Modifiez le script `build-and-push-all.ps1` pour changer le tag:

```powershell
# Dans le script, remplacez :latest par :v1.0.0 par exemple
$fullImageName = "${DOCKER_USERNAME}/${imageName}:v1.0.0"
```

Puis mettez à jour `docker-compose.hub.yml` pour utiliser le même tag.

## 🐛 Dépannage

### Les images ne se construisent pas

1. Vérifiez que tous les Dockerfiles existent dans les répertoires des services
2. Vérifiez que les fichiers `requirements.txt` existent dans chaque service
3. Vérifiez les logs de construction: `docker build` affichera les erreurs

### Les services ne démarrent pas

1. Vérifiez les logs: `docker-compose -f docker-compose.hub.yml logs [service-name]`
2. Vérifiez que les variables d'environnement sont correctement définies
3. Vérifiez que les volumes sont correctement montés (notamment `./models`)

### Erreur de connexion entre services

1. Vérifiez que tous les services sont sur le même réseau Docker (`water_quality_network`)
2. Utilisez les noms de services Docker comme hostnames (ex: `mysql`, `citizen-notifier-service`)
3. Vérifiez les healthchecks: `docker-compose -f docker-compose.hub.yml ps`

### Les modèles ne sont pas trouvés

Assurez-vous que le répertoire `models/` contient:
- `water_quality_model.pkl`
- `scaler.pkl`
- `imputer.pkl`

Et que le volume est correctement monté dans `docker-compose.hub.yml`.

## 📝 Notes Importantes

1. **Volumes**: Les répertoires `models/`, `images/`, et `shared/` doivent être montés comme volumes pour que l'application fonctionne correctement.

2. **Base de données**: Le script SQL `water_quality_db.sql` sera exécuté automatiquement lors du premier démarrage de MySQL.

3. **Sécurité**: Ne commitez jamais vos credentials Docker Hub ou vos clés Clerk dans le dépôt Git.

4. **Performance**: La première construction des images peut prendre du temps. Les builds suivants seront plus rapides grâce au cache Docker.

## 🔄 Mise à Jour des Images

Pour mettre à jour les images après des modifications:

```powershell
# 1. Reconstruire et pousser
.\build-and-push-all.ps1

# 2. Redémarrer les services
docker-compose -f docker-compose.hub.yml down
docker-compose -f docker-compose.hub.yml pull
docker-compose -f docker-compose.hub.yml up -d
```

## 📚 Ressources

- [Documentation Docker Hub](https://docs.docker.com/docker-hub/)
- [Documentation Docker Compose](https://docs.docker.com/compose/)
- [Architecture Microservices](./services/README.md)


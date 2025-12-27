# 🚀 Guide de Démarrage Rapide - Docker Hub

## Étape 1: Configuration

1. Copiez le fichier `.env.example` vers `.env`:
   ```powershell
   copy .env.example .env
   ```

2. Éditez `.env` et remplacez les valeurs par vos propres credentials Docker Hub.

## Étape 2: Construire et Pousser les Images

### Option A: Toutes les images (recommandé)
```powershell
.\build-and-push-all.ps1
```

Le script va:
- ✅ Construire l'application Streamlit (Port 8501)
- ✅ Construire tous les microservices (ports 8001-8008)
- ✅ Les tagger avec votre nom d'utilisateur Docker Hub
- ✅ Les pousser vers Docker Hub

### Option B: Uniquement Streamlit
```powershell
.\build-streamlit-only.ps1
```

Pour construire et pousser uniquement l'application Streamlit.

## Étape 3: Lancer l'Application

```powershell
# Lancer tous les services
docker-compose -f docker-compose.hub.yml up -d

# Voir les logs
docker-compose -f docker-compose.hub.yml logs -f

# Vérifier le statut
docker-compose -f docker-compose.hub.yml ps
```

## Étape 4: Accéder à l'Application

- **Interface principale**: http://localhost:8501
- **API Documentation**: 
  - Prediction: http://localhost:8002/docs
  - Data Simulation: http://localhost:8001/docs
  - Incident Manager: http://localhost:8003/docs
  - Citizen Notifier: http://localhost:8004/docs
  - Clerk Auth: http://localhost:8005/docs
  - Quality Analysis: http://localhost:8008/docs

## Arrêter l'Application

```powershell
docker-compose -f docker-compose.hub.yml down
```

## 📚 Documentation Complète

Pour plus de détails, consultez [DOCKER_HUB_DEPLOYMENT.md](./DOCKER_HUB_DEPLOYMENT.md)


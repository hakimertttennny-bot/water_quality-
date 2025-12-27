# 🐳 Docker Hub - Images Microservices

## ✅ Configuration Complète

Tous les fichiers sont prêts pour construire et pousser vos images vers Docker Hub, **y compris l'application Streamlit (port 8501)**.

## 📦 Images Docker Hub

Le script `build-and-push-all.ps1` va créer **7 images** :

| # | Service | Port | Image Docker Hub |
|---|---------|------|-----------------|
| 1 | **Streamlit App** | 8501 | `username/wq-microservice-streamlit:latest` |
| 2 | Data Simulation | 8001 | `username/wq-microservice-data-simulation:latest` |
| 3 | Prediction | 8002 | `username/wq-microservice-prediction:latest` |
| 4 | Incident Manager | 8003 | `username/wq-microservice-incident-manager:latest` |
| 5 | Citizen Notifier | 8004 | `username/wq-microservice-citizen-notifier:latest` |
| 6 | Clerk Auth | 8005 | `username/wq-microservice-clerk-auth:latest` |
| 7 | Quality Analysis | 8008 | `username/wq-microservice-quality-analysis:latest` |

## 🚀 Utilisation Rapide

### 1. Construire et pousser TOUTES les images (y compris Streamlit)

```powershell
.\build-and-push-all.ps1
```

### 2. Construire uniquement Streamlit

```powershell
.\build-streamlit-only.ps1
```

### 3. Lancer l'application complète

```powershell
docker-compose -f docker-compose.hub.yml up -d
```

## 📋 Fichiers Créés

- ✅ `build-and-push-all.ps1` - Script principal (toutes les images)
- ✅ `build-streamlit-only.ps1` - Script pour Streamlit uniquement
- ✅ `docker-compose.hub.yml` - Configuration Docker Compose avec images Docker Hub
- ✅ `DOCKER_HUB_DEPLOYMENT.md` - Documentation complète
- ✅ `QUICK_START.md` - Guide de démarrage rapide

## 🎯 Prochaines Étapes

1. **Exécutez le script** : `.\build-and-push-all.ps1`
2. **Entrez vos credentials Docker Hub** quand demandé
3. **Attendez la construction** de toutes les images
4. **Confirmez le push** vers Docker Hub
5. **Lancez l'application** : `docker-compose -f docker-compose.hub.yml up -d`

## 📚 Documentation

- [Guide Complet](./DOCKER_HUB_DEPLOYMENT.md)
- [Démarrage Rapide](./QUICK_START.md)

---

**Note importante** : L'application Streamlit (port 8501) est **incluse** dans le script `build-and-push-all.ps1` et sera construite et poussée avec tous les autres microservices.


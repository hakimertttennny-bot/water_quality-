# Guide de Démarrage des Services

## 🚀 Services Microservices

Le système utilise une architecture microservices. Chaque service doit être démarré séparément.

## 📋 Services Disponibles

### 1. Service de Notifications (Port 8004)
**Obligatoire pour:** Envoi de notifications aux citoyens

**Démarrer:**
```bash
# Option 1: Script simple
cd water
python scripts/start_notification_service.py

# Option 2: Directement
cd water/services/citizen-notifier
python main.py

# Option 3: Avec Docker
cd water/services/citizen-notifier
docker build -t citizen-notifier-service .
docker run -p 8004:8004 citizen-notifier-service
```

**Vérifier:**
- Ouvrez: http://localhost:8004/docs
- Ou: http://localhost:8004/health

### 2. Service de Prédiction (Port 8002)
**Obligatoire pour:** Prédictions de qualité d'eau via API

**Démarrer:**
```bash
cd water/services/prediction
python main.py
```

**Vérifier:**
- http://localhost:8002/docs
- http://localhost:8002/health

### 3. Service de Simulation (Port 8001)
**Optionnel:** Simulation de données

**Démarrer:**
```bash
cd water/services/data-simulation
python main.py
```

### 4. Service de Gestion d'Incidents (Port 8003)
**Optionnel:** Gestion des incidents

**Démarrer:**
```bash
cd water/services/incident-manager
python main.py
```

## 🎯 Démarrage Rapide (Tous les Services)

### Avec Docker Compose (Recommandé)

```bash
cd water
docker-compose -f docker-compose.microservices.yml up -d
```

### Manuellement (Terminaux Séparés)

Ouvrez 4 terminaux et exécutez dans chacun:

**Terminal 1 - Notifications:**
```bash
cd water/services/citizen-notifier
python main.py
```

**Terminal 2 - Prédiction:**
```bash
cd water/services/prediction
python main.py
```

**Terminal 3 - Simulation:**
```bash
cd water/services/data-simulation
python main.py
```

**Terminal 4 - Incidents:**
```bash
cd water/services/incident-manager
python main.py
```

## ✅ Vérification

Tous les services devraient répondre sur leurs ports respectifs:
- http://localhost:8001/health (Simulation)
- http://localhost:8002/health (Prédiction)
- http://localhost:8003/health (Incidents)
- http://localhost:8004/health (Notifications)

## 🔧 Problèmes Courants

### "Port already in use"
- Un autre processus utilise le port
- Arrêtez le processus ou changez le port dans le code

### "Module not found"
- Installez les dépendances: `pip install -r requirements.txt`
- Depuis le dossier du service

### Service ne démarre pas
- Vérifiez les logs dans le terminal
- Vérifiez que Python 3.11+ est installé
- Vérifiez que toutes les dépendances sont installées

## 📝 Note pour Streamlit

L'application Streamlit (`app.py`) peut fonctionner **sans** les microservices, mais certaines fonctionnalités seront limitées:
- ✅ Prédiction locale (fonctionne)
- ❌ Notifications (nécessite le service)
- ❌ API de prédiction externe (nécessite le service)

Pour une expérience complète, démarrez au minimum le **Service de Notifications** (port 8004).


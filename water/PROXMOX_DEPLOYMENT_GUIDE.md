# Guide de Déploiement sur Proxmox - Water Quality System

Ce guide vous explique comment déployer le système de qualité d'eau sur Proxmox VE en utilisant un conteneur LXC.

## Table des matières

1. [Prérequis](#prérequis)
2. [Création du conteneur LXC sur Proxmox](#création-du-conteneur-lxc-sur-proxmox)
3. [Configuration du conteneur](#configuration-du-conteneur)
4. [Installation de Docker et Docker Compose](#installation-de-docker-et-docker-compose)
5. [Configuration réseau](#configuration-réseau)
6. [Préparation de l'environnement](#préparation-de-lenvironnement)
7. [Déploiement de l'application](#déploiement-de-lapplication)
8. [Configuration des services](#configuration-des-services)
9. [Vérification et tests](#vérification-et-tests)
10. [Monitoring et maintenance](#monitoring-et-maintenance)
11. [Dépannage](#dépannage)

---

## Prérequis

### Sur Proxmox

- Proxmox VE installé et fonctionnel
- Accès root ou utilisateur avec privilèges
- Au moins 2 Go de RAM disponible
- Au moins 30 Go d'espace disque
- Connexion Internet active
- Template LXC disponible (Ubuntu 22.04 ou Debian 12)

### Ressources recommandées pour le conteneur LXC

- **CPU**: 2-4 cores
- **RAM**: 4-8 GB
- **Disque**: 30-50 GB
- **Réseau**: Bridge avec accès Internet

---

## Création du conteneur LXC sur Proxmox

### Étape 1: Télécharger un template (si nécessaire)

1. Connectez-vous à l'interface Proxmox (https://votre-ip-proxmox:8006)
2. Allez dans **"local"** > **"CT Templates"**
3. Cliquez sur **"Templates"** en haut
4. Téléchargez un template :
   - **Ubuntu 22.04** (recommandé)
   - Ou **Debian 12**

### Étape 2: Créer un nouveau conteneur LXC

1. Dans l'interface Proxmox, cliquez sur **"Create CT"** en haut à droite
2. Suivez l'assistant de création :

#### General
- **Node**: Sélectionnez votre nœud Proxmox
- **CT ID**: Auto ou spécifiez (ex: 100)
- **Hostname**: `water-quality-app`
- **Password**: Définissez un mot de passe root
- **SSH Public Key**: (optionnel) Ajoutez votre clé SSH publique

#### Template
- **Template**: Sélectionnez **ubuntu-22.04-standard** ou **debian-12-standard**
- **Storage**: Sélectionnez votre storage (local, local-lvm, etc.)

#### Root Disk
- **Disk size**: 30 GB minimum (50 GB recommandé)
- **Storage**: Même storage que le template

#### CPU
- **Cores**: 2-4 cores
- **CPU units**: 1024 (par défaut)

#### Memory
- **Memory**: 4096 MB (4 GB) minimum, 8192 MB (8 GB) recommandé
- **Swap**: 2048 MB (2 GB)

#### Network
- **IPv4/CIDR**: DHCP (recommandé) ou IP statique (ex: 192.168.1.100/24)
- **Gateway (IPv4)**: Laissez vide si DHCP, sinon votre gateway (ex: 192.168.1.1)
- **Bridge**: vmbr0 (ou votre bridge principal)
- **VLAN Tag**: (optionnel) Si vous utilisez des VLANs

#### DNS
- **Domain**: (optionnel) Votre domaine local
- **DNS servers**: 8.8.8.8, 8.8.4.4 (ou vos serveurs DNS)

#### Confirm
- Vérifiez toutes les configurations
- Cochez **"Start after created"**
- Cliquez sur **"Finish"**

### Étape 3: Accéder au conteneur

1. Le conteneur démarre automatiquement
2. Accédez via la console Proxmox ou SSH :
```bash
# Depuis Proxmox (console)
pct enter 100  # Remplacez 100 par votre CT ID

# Ou via SSH (si configuré)
ssh root@ip-du-conteneur
```

### Étape 4: Configuration initiale du conteneur

1. Mettez à jour le système :
```bash
apt update && apt upgrade -y
```

2. Installez les outils essentiels :
```bash
apt install -y curl wget git vim net-tools sudo
```

3. Créez un utilisateur avec sudo (optionnel mais recommandé) :
```bash
adduser votre-utilisateur
usermod -aG sudo votre-utilisateur
```

4. Configurez le firewall (optionnel mais recommandé) :
```bash
apt install -y ufw
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 8501/tcp  # Streamlit
ufw allow 8001/tcp  # Data Simulation
ufw allow 8003/tcp  # Incident Manager
ufw allow 8004/tcp  # Citizen Notifier
ufw allow 8006/tcp  # Kafka Consumer
ufw enable
```

### Étape 5: Activer les fonctionnalités nécessaires pour Docker

1. Éditez le fichier de configuration du conteneur :
```bash
# Depuis Proxmox (sur le nœud, pas dans le conteneur)
nano /etc/pve/lxc/100.conf  # Remplacez 100 par votre CT ID
```

2. Ajoutez ces lignes pour permettre Docker dans LXC :
```
lxc.apparmor.profile: unconfined
lxc.cgroup.devices.allow: a
lxc.cap.drop:
```

3. Redémarrez le conteneur depuis Proxmox :
```bash
pct stop 100
pct start 100
```

---

## Installation de Docker et Docker Compose

### Étape 1: Installer Docker

```bash
# Supprimer les anciennes versions
sudo apt remove -y docker docker-engine docker.io containerd runc

# Installer les dépendances
sudo apt update
sudo apt install -y ca-certificates curl gnupg lsb-release

# Ajouter la clé GPG officielle de Docker
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# Ajouter le dépôt Docker
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Installer Docker
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Ajouter l'utilisateur au groupe docker
sudo usermod -aG docker $USER

# Démarrer Docker
sudo systemctl enable docker
sudo systemctl start docker

# Vérifier l'installation
docker --version
```

### Étape 2: Installer Docker Compose (si pas déjà inclus)

Docker Compose V2 est inclus avec Docker Desktop. Vérifiez :

```bash
docker compose version
```

Si besoin, installez Docker Compose standalone :

```bash
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

### Étape 3: Configuration Docker

```bash
# Créer le répertoire pour les données Docker
sudo mkdir -p /etc/docker

# Configurer Docker pour utiliser systemd
sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  },
  "storage-driver": "overlay2"
}
EOF

# Redémarrer Docker
sudo systemctl restart docker
```

---

## Configuration réseau

### Option 1: Accès direct (recommandé pour développement)

Le conteneur utilise le bridge Proxmox et obtient une IP via DHCP.

### Option 2: Configuration IP statique dans Proxmox

1. **Depuis l'interface Proxmox** :
   - Allez dans le conteneur > **Network**
   - Cliquez sur **Edit**
   - Changez **IPv4/CIDR** en IP statique (ex: `192.168.1.100/24`)
   - Ajoutez **Gateway (IPv4)** (ex: `192.168.1.1`)
   - Cliquez sur **OK**

2. **Ou depuis la ligne de commande Proxmox** :
```bash
# Éditer la configuration du conteneur
nano /etc/pve/lxc/100.conf  # Remplacez 100 par votre CT ID

# Ajouter/modifier ces lignes :
net0: name=eth0,bridge=vmbr0,firewall=1,hwaddr=XX:XX:XX:XX:XX:XX,ip=192.168.1.100/24,gw=192.168.1.1

# Redémarrer le conteneur
pct restart 100
```

3. **Depuis le conteneur** (si configuration manuelle) :
```bash
# Éditer le fichier de configuration réseau
nano /etc/netplan/00-installer-config.yaml

# Configuration pour IP statique :
network:
  version: 2
  renderer: networkd
  ethernets:
    eth0:  # Interface par défaut dans LXC
      dhcp4: no
      addresses:
        - 192.168.1.100/24  # Remplacez par votre IP
      gateway4: 192.168.1.1  # Remplacez par votre gateway
      nameservers:
        addresses:
          - 8.8.8.8
          - 8.8.4.4

# Appliquer la configuration
netplan apply
```

### Option 3: Reverse Proxy (recommandé pour production)

Installez Nginx comme reverse proxy :

```bash
sudo apt install -y nginx certbot python3-certbot-nginx
```

Configuration Nginx (à créer dans `/etc/nginx/sites-available/water-quality`) :

```nginx
server {
    listen 80;
    server_name votre-domaine.com;  # Remplacez par votre domaine

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /api/ {
        proxy_pass http://localhost:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

Activez le site :
```bash
sudo ln -s /etc/nginx/sites-available/water-quality /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Préparation de l'environnement

### Étape 1: Cloner ou transférer le projet

**Option A: Via Git**
```bash
cd /opt
sudo git clone https://votre-repo/water-quality.git
sudo chown -R $USER:$USER water-quality
cd water-quality/water
```

**Option B: Via SCP depuis votre machine locale**
```bash
# Depuis votre machine locale
scp -r water-quality/ root@container-ip:/opt/
```

**Option C: Via Proxmox (upload de fichiers)**
1. Utilisez l'interface Proxmox pour uploader les fichiers
2. Ou utilisez `scp` via la console

### Étape 2: Créer les répertoires nécessaires

```bash
cd /opt/water-quality/water
mkdir -p models images logs
chmod -R 755 models images logs
```

### Étape 3: Configurer les variables d'environnement

Créez un fichier `.env` dans le répertoire `water/` :

```bash
cd /opt/water-quality/water
nano .env
```

Contenu du fichier `.env` :

```env
# Base de données MySQL
DB_HOST=mysql
DB_NAME=water_quality_db
DB_USER=root
DB_PASSWORD=rootpassword
DB_PORT=3306

# Services Microservices
NOTIFICATION_SERVICE_HOST=citizen-notifier-service
NOTIFICATION_SERVICE_PORT=8004
CLERK_AUTH_SERVICE_HOST=clerk-auth-service
DATA_SIMULATION_SERVICE_HOST=data-simulation-service
INCIDENT_MANAGER_SERVICE_HOST=incident-manager-service

# Kafka Configuration
KAFKA_BOOTSTRAP_SERVERS=54.226.8.25:9092
KAFKA_TOPIC=claims.WQD
KAFKA_GROUP_ID=water-quality-consumers

# Streamlit
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=0.0.0.0
```

### Étape 4: Préparer les modèles ML (si disponibles)

Si vous avez des modèles ML entraînés :

```bash
# Copier les modèles dans le répertoire models/
cp /chemin/vers/vos/modeles/*.pkl /opt/water-quality/water/models/
```

---

## Déploiement de l'application

### Étape 1: Construire les images Docker

```bash
cd /opt/water-quality/water

# Construire toutes les images
docker-compose build

# Ou construire une image spécifique
docker-compose build streamlit-app
docker-compose build data-simulation
docker-compose build incident-manager
docker-compose build citizen-notifier
docker-compose build kafka-consumer
```

### Étape 2: Démarrer les services

```bash
# Démarrer tous les services
docker-compose up -d

# Vérifier le statut
docker-compose ps

# Voir les logs
docker-compose logs -f
```

### Étape 3: Vérifier que tous les services sont démarrés

```bash
# Vérifier les conteneurs
docker ps

# Vérifier les health checks
docker-compose ps

# Vérifier les logs de chaque service
docker-compose logs streamlit-app
docker-compose logs data-simulation
docker-compose logs kafka-consumer
```

### Étape 4: Initialiser la base de données

```bash
# Attendre que MySQL soit prêt
docker-compose exec mysql mysqladmin ping -h localhost -uroot -prootpassword

# Exécuter le script d'initialisation (si disponible)
docker-compose exec streamlit-app python scripts/setup_database.py
```

---

## Configuration des services

### Configuration MySQL

1. Accéder à MySQL :
```bash
docker-compose exec mysql mysql -uroot -prootpassword
```

2. Créer la base de données (si nécessaire) :
```sql
CREATE DATABASE IF NOT EXISTS water_quality_db;
USE water_quality_db;
```

3. Vérifier les tables :
```sql
SHOW TABLES;
```

### Configuration Kafka

Vérifiez que le consumer peut se connecter à Kafka :

```bash
# Vérifier les logs du consumer
docker-compose logs kafka-consumer | grep -i kafka

# Tester la connexion depuis le conteneur
docker-compose exec kafka-consumer python -c "
from kafka import KafkaConsumer
consumer = KafkaConsumer('claims.WQD', bootstrap_servers='54.226.8.25:9092', group_id='water-quality-consumers')
print('Connexion Kafka OK')
"
```

### Configuration des ports

Vérifiez que les ports sont accessibles :

```bash
# Depuis le conteneur
curl http://localhost:8501  # Streamlit
curl http://localhost:8001/health  # Data Simulation
curl http://localhost:8003/health  # Incident Manager
curl http://localhost:8004/health  # Citizen Notifier
curl http://localhost:8006/health  # Kafka Consumer
```

---

## Vérification et tests

### Test 1: Vérifier l'accès à l'application

Depuis un navigateur ou curl :

```bash
# Depuis le conteneur
curl http://localhost:8501

# Depuis une autre machine sur le réseau
curl http://container-ip:8501
```

### Test 2: Tester les endpoints des microservices

```bash
# Data Simulation
curl http://localhost:8001/health
curl http://localhost:8001/docs

# Incident Manager
curl http://localhost:8003/health
curl http://localhost:8003/api/incidents

# Citizen Notifier
curl http://localhost:8004/health
curl http://localhost:8004/api/notifications

# Kafka Consumer
curl http://localhost:8006/health
curl http://localhost:8006/api/stats
```

### Test 3: Tester la simulation de données

```bash
# Simuler des données via l'API
curl -X POST http://localhost:8001/api/simulate \
  -H "Content-Type: application/json" \
  -d '{"include_anomaly": false, "zone_name": "Test Zone"}'
```

### Test 4: Vérifier Kafka

```bash
# Vérifier que les messages sont publiés
docker-compose logs data-simulation | grep -i kafka

# Vérifier que les messages sont consommés
docker-compose logs kafka-consumer | grep -i "message reçu"
```

---

## Monitoring et maintenance

### Monitoring des ressources

1. **Sur Proxmox** :
   - Utilisez l'interface Proxmox pour surveiller CPU, RAM, disque
   - Configurez des alertes dans Proxmox

2. **Sur le conteneur** :
```bash
# Utiliser htop pour surveiller les ressources
sudo apt install -y htop
htop

# Surveiller Docker
docker stats

# Surveiller l'espace disque
df -h
docker system df
```

### Logs

```bash
# Voir tous les logs
docker-compose logs -f

# Logs d'un service spécifique
docker-compose logs -f streamlit-app
docker-compose logs -f data-simulation
docker-compose logs -f kafka-consumer

# Logs avec rotation (dernières 100 lignes)
docker-compose logs --tail=100 streamlit-app
```

### Sauvegarde

1. **Sauvegarder la base de données** :
```bash
# Créer un script de sauvegarde
cat > /opt/backup-db.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/backups"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

docker-compose exec -T mysql mysqldump -uroot -prootpassword water_quality_db > $BACKUP_DIR/db_backup_$DATE.sql
gzip $BACKUP_DIR/db_backup_$DATE.sql

# Garder seulement les 7 derniers backups
find $BACKUP_DIR -name "db_backup_*.sql.gz" -mtime +7 -delete
EOF

chmod +x /opt/backup-db.sh

# Ajouter au cron (sauvegarde quotidienne à 2h du matin)
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/backup-db.sh") | crontab -
```

2. **Sauvegarder les volumes Docker** :
```bash
# Sauvegarder les volumes
docker run --rm -v water_mysql_data:/data -v /opt/backups:/backup ubuntu tar czf /backup/mysql_data_$(date +%Y%m%d).tar.gz /data
```

### Mise à jour

```bash
cd /opt/water-quality/water

# Arrêter les services
docker-compose down

# Mettre à jour le code (si via Git)
git pull

# Reconstruire les images
docker-compose build

# Redémarrer les services
docker-compose up -d
```

---

## Dépannage

### Problème: Les services ne démarrent pas

```bash
# Vérifier les logs
docker-compose logs

# Vérifier l'espace disque
df -h

# Vérifier la mémoire
free -h

# Redémarrer Docker
sudo systemctl restart docker
docker-compose up -d
```

### Problème: Port déjà utilisé

```bash
# Trouver le processus utilisant le port
sudo netstat -tulpn | grep :8501

# Arrêter le processus ou changer le port dans docker-compose.yml
```

### Problème: Connexion à MySQL échoue

```bash
# Vérifier que MySQL est démarré
docker-compose ps mysql

# Vérifier les logs MySQL
docker-compose logs mysql

# Redémarrer MySQL
docker-compose restart mysql
```

### Problème: Kafka Consumer ne consomme pas

```bash
# Vérifier la connexion Kafka
docker-compose exec kafka-consumer ping -c 3 54.226.8.25

# Vérifier les logs
docker-compose logs kafka-consumer

# Vérifier la configuration
docker-compose exec kafka-consumer env | grep KAFKA
```

### Problème: Application inaccessible depuis l'extérieur

1. Vérifier le firewall :
```bash
sudo ufw status
sudo ufw allow 8501/tcp
```

2. Vérifier la configuration réseau Proxmox :
   - Vérifier que le bridge est correctement configuré
   - Vérifier que le conteneur a une IP accessible
   - Vérifier la configuration réseau du conteneur dans Proxmox

3. Vérifier les règles de routage Proxmox

### Problème: Performance lente

1. Augmenter les ressources du conteneur dans Proxmox :
   - Allez dans le conteneur > **Resources**
   - Augmentez CPU cores et Memory
   - Redémarrez le conteneur

2. Optimiser Docker :
```bash
# Nettoyer les ressources inutilisées
docker system prune -a

# Limiter les logs
docker-compose down
docker-compose up -d
```

---

## Avantages des conteneurs LXC vs VM

### Pourquoi utiliser LXC au lieu d'une VM ?

1. **Performance** :
   - Démarrage plus rapide (quelques secondes vs plusieurs minutes)
   - Utilisation mémoire plus efficace (pas d'overhead de virtualisation)
   - Meilleure performance I/O
   - Consommation CPU réduite

2. **Ressources** :
   - Consommation RAM réduite (pas de kernel séparé)
   - Moins d'espace disque nécessaire
   - Meilleure utilisation du CPU

3. **Gestion** :
   - Snapshot plus rapides
   - Clonage instantané
   - Migration simplifiée
   - Backup plus rapide

### Limitations à connaître

- LXC partage le kernel avec l'hôte Proxmox
- Certaines fonctionnalités système peuvent être limitées
- Docker nécessite une configuration spéciale (déjà couverte dans ce guide)
- Moins d'isolation qu'une VM complète

### Sauvegarde du conteneur LXC

1. **Snapshot manuel** :
```bash
# Depuis Proxmox (sur le nœud)
pct snapshot 100 backup-$(date +%Y%m%d)
```

2. **Snapshot automatique** :
   - Allez dans le conteneur > **Snapshots**
   - Cliquez sur **Add**
   - Configurez la planification (quotidienne, hebdomadaire, etc.)

3. **Backup complet** :
```bash
# Depuis Proxmox
vzdump 100 --storage local --compress gzip
```

### Restauration depuis un snapshot

```bash
# Lister les snapshots
pct listsnapshot 100

# Restaurer un snapshot
pct rollback 100 backup-20241221

# Redémarrer le conteneur
pct start 100
```

## Configuration avancée

### Utiliser Docker Hub pour les images

Si vous avez poussé les images sur Docker Hub, modifiez `docker-compose.yml` pour utiliser les images :

```yaml
services:
  streamlit-app:
    image: votre-username/water-prediction-streamlit:latest
    # ... reste de la config
```

### Configuration SSL/HTTPS

1. Installer Certbot :
```bash
sudo apt install -y certbot python3-certbot-nginx
```

2. Obtenir un certificat :
```bash
sudo certbot --nginx -d votre-domaine.com
```

3. Certificat auto-renouvellement :
```bash
sudo certbot renew --dry-run
```

### Configuration de monitoring avec Prometheus/Grafana

(Optionnel - à ajouter selon vos besoins)

---

## Checklist de déploiement

- [ ] Template LXC téléchargé (Ubuntu 22.04 ou Debian 12)
- [ ] Conteneur LXC créé sur Proxmox avec ressources suffisantes
- [ ] Fonctionnalités Docker activées dans la configuration LXC
- [ ] Système d'exploitation mis à jour
- [ ] Docker et Docker Compose installés
- [ ] Réseau configuré (IP statique ou DHCP)
- [ ] Projet cloné/transféré sur le conteneur
- [ ] Fichier `.env` créé avec les bonnes valeurs
- [ ] Modèles ML copiés (si disponibles)
- [ ] Images Docker construites
- [ ] Services démarrés avec `docker-compose up -d`
- [ ] Base de données initialisée
- [ ] Tous les health checks passent
- [ ] Application accessible via navigateur
- [ ] Kafka Consumer connecté et consomme les messages
- [ ] Sauvegardes configurées
- [ ] Monitoring configuré
- [ ] Firewall configuré
- [ ] Documentation mise à jour

---

## Support et ressources

- Documentation Proxmox: https://pve.proxmox.com/pve-docs/
- Documentation Docker: https://docs.docker.com/
- Documentation Docker Compose: https://docs.docker.com/compose/

---

## Notes importantes

1. **Sécurité** :
   - Changez tous les mots de passe par défaut
   - Configurez un firewall
   - Utilisez HTTPS en production
   - Limitez l'accès SSH

2. **Performance** :
   - Utilisez SSD pour de meilleures performances
   - Allouez suffisamment de RAM
   - Surveillez l'utilisation des ressources

3. **Sauvegardes** :
   - Configurez des sauvegardes régulières
   - Testez la restauration des sauvegardes
   - Gardez plusieurs copies des sauvegardes

4. **Mises à jour** :
   - Mettez à jour régulièrement le système
   - Surveillez les mises à jour de sécurité
   - Testez les mises à jour dans un environnement de test d'abord

---

**Dernière mise à jour**: 2024


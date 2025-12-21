# Guide Rapide - Résolution des Problèmes

## 🔧 Problème 1: Sidebar ne s'ouvre pas

### Solution
La sidebar est maintenant gérée nativement par Streamlit. Pour l'ouvrir/fermer:

1. **Utilisez le bouton hamburger (☰)** en haut à gauche de l'écran
2. Ou utilisez le raccourci clavier: `Ctrl + \` (Windows/Linux) ou `Cmd + \` (Mac)

**Note:** Le code JavaScript complexe a été supprimé car il causait des problèmes. Streamlit gère maintenant la sidebar automatiquement.

## 🔧 Problème 2: Connexion à la base de données

### Solution Rapide

#### Étape 1: Vérifier le fichier `.env`

Le fichier `.env` doit exister dans le dossier `water/` avec votre mot de passe MySQL:

```env
DB_HOST=localhost
DB_NAME=water_quality_db
DB_USER=root
DB_PASSWORD=votre_mot_de_passe_ici
DB_PORT=3306
```

#### Étape 2: Démarrer MySQL

**Windows:**
```powershell
net start MySQL80
# ou
net start MySQL
```

**Si vous utilisez XAMPP/WAMP:**
- Ouvrez le panneau de contrôle
- Démarrez le service MySQL

#### Étape 3: Créer la base de données

```bash
cd water
python scripts/setup_database.py
python scripts/populate_database.py
```

#### Étape 4: Tester la connexion

```bash
python scripts/test_database_connection.py
```

### Solution Alternative: Utiliser Docker

Si MySQL n'est pas installé localement:

```bash
# Démarrer MySQL avec Docker
docker-compose up -d mysql

# Attendre quelques secondes, puis:
python scripts/setup_database.py
python scripts/populate_database.py
```

### Mode Dégradé

L'application peut fonctionner **sans base de données** en mode dégradé:
- ✅ Prédiction de qualité d'eau (fonctionne)
- ✅ Simulation (fonctionne)
- ❌ Enregistrements en base (non disponible)
- ❌ Statistiques par zone (non disponible)

## 📝 Commandes Utiles

```bash
# Créer le fichier .env (si manquant)
python scripts/create_env_file.py

# Tester la connexion
python scripts/test_database_connection.py

# Configurer la base de données
python scripts/setup_database.py

# Peupler avec des données d'exemple
python scripts/populate_database.py
```

## 🆘 Aide Supplémentaire

Consultez `DATABASE_SETUP.md` pour plus de détails sur la configuration de la base de données.


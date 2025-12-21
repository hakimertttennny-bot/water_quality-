# Solution: Base de Données Non Disponible

## 🔍 Diagnostic

Le problème principal est que **le mot de passe MySQL est vide** dans le fichier `.env`.

## ✅ Solution Rapide

### Option 1: Utiliser le script automatique

```bash
cd water
python scripts/fix_database_password.py
```

Le script vous demandera votre mot de passe MySQL et mettra à jour le fichier `.env` automatiquement.

### Option 2: Modifier manuellement le fichier `.env`

1. Ouvrez le fichier `water/.env` dans un éditeur de texte
2. Trouvez la ligne `DB_PASSWORD=`
3. Ajoutez votre mot de passe MySQL après le `=`:

```env
DB_HOST=localhost
DB_NAME=water_quality_db
DB_USER=root
DB_PASSWORD=votre_mot_de_passe_ici  ← Ajoutez votre mot de passe ici
DB_PORT=3306
```

4. Sauvegardez le fichier

### Option 3: Si MySQL n'a pas de mot de passe

Si votre installation MySQL n'a pas de mot de passe pour `root`, laissez `DB_PASSWORD=` vide mais assurez-vous que MySQL accepte les connexions sans mot de passe.

## 🔧 Vérifications Supplémentaires

### 1. Vérifier que MySQL est démarré

**Windows:**
```powershell
# Vérifier les services MySQL
Get-Service MySQL*

# Démarrer MySQL
net start MySQL80
# ou
net start MySQL
```

**Si vous utilisez XAMPP/WAMP:**
- Ouvrez le panneau de contrôle
- Démarrez le service MySQL

### 2. Tester la connexion manuellement

```bash
# Depuis la ligne de commande MySQL
mysql -u root -p
# Entrez votre mot de passe quand demandé
```

### 3. Vérifier que la base de données existe

```bash
# Tester avec le script de diagnostic
python scripts/diagnose_database.py
```

### 4. Créer la base de données (si elle n'existe pas)

```bash
python scripts/setup_database.py
python scripts/populate_database.py
```

## 📋 Configuration Complète

Votre fichier `.env` devrait ressembler à ceci:

```env
# Configuration de la base de données MySQL
DB_HOST=localhost
DB_NAME=water_quality_db
DB_USER=root
DB_PASSWORD=votre_mot_de_passe_mysql
DB_PORT=3306
```

## 🧪 Test Final

Après avoir configuré le mot de passe, testez la connexion:

```bash
python scripts/test_database_connection.py
```

Vous devriez voir:
```
[OK] Connexion reussie!
```

## ❓ Problèmes Courants

### "Access denied for user 'root'@'localhost'"
- **Cause:** Mot de passe incorrect
- **Solution:** Vérifiez le mot de passe dans `.env`

### "Can't connect to MySQL server"
- **Cause:** MySQL n'est pas démarré
- **Solution:** Démarrez MySQL avec `net start MySQL80`

### "Unknown database 'water_quality_db'"
- **Cause:** La base de données n'existe pas
- **Solution:** Exécutez `python scripts/setup_database.py`

### Port 3306 bloqué
- **Cause:** Firewall ou autre service utilise le port
- **Solution:** Vérifiez avec `netstat -an | findstr 3306`

## 💡 Astuce

Si vous ne connaissez pas votre mot de passe MySQL:
1. Essayez de vous connecter avec MySQL Workbench ou phpMyAdmin
2. Ou réinitialisez le mot de passe MySQL (voir documentation MySQL)


"""
Script de diagnostic pour la connexion à la base de données
"""
import sys
import os

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def diagnose():
    """Diagnostiquer les problèmes de connexion"""
    print("=" * 60)
    print("DIAGNOSTIC DE LA BASE DE DONNEES")
    print("=" * 60)
    
    # 1. Vérifier le fichier .env
    print("\n[1] Verification du fichier .env...")
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    if os.path.exists(env_path):
        print(f"   [OK] Fichier .env trouve: {env_path}")
        with open(env_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if 'DB_PASSWORD' in content:
                # Vérifier si le mot de passe est vide
                for line in content.split('\n'):
                    if line.startswith('DB_PASSWORD'):
                        pwd = line.split('=')[1].strip() if '=' in line else ''
                        if not pwd:
                            print("   [!] ATTENTION: DB_PASSWORD est vide dans .env")
                            print("      Ajoutez votre mot de passe MySQL apres DB_PASSWORD=")
                        else:
                            print(f"   [OK] Mot de passe configure (longueur: {len(pwd)} caracteres)")
    else:
        print(f"   [ERREUR] Fichier .env non trouve: {env_path}")
        print("   Solution: python scripts/create_env_file.py")
        return False
    
    # 2. Vérifier les imports
    print("\n[2] Verification des modules Python...")
    try:
        import mysql.connector
        print("   [OK] mysql-connector-python installe")
    except ImportError:
        print("   [ERREUR] mysql-connector-python non installe")
        print("   Solution: pip install mysql-connector-python")
        return False
    
    try:
        from dotenv import load_dotenv
        print("   [OK] python-dotenv installe")
    except ImportError:
        print("   [ERREUR] python-dotenv non installe")
        print("   Solution: pip install python-dotenv")
        return False
    
    # 3. Charger les variables d'environnement
    print("\n[3] Chargement des variables d'environnement...")
    from dotenv import load_dotenv
    load_dotenv(env_path)
    
    db_host = os.getenv('DB_HOST', 'localhost')
    db_name = os.getenv('DB_NAME', 'water_quality_db')
    db_user = os.getenv('DB_USER', 'root')
    db_password = os.getenv('DB_PASSWORD', '')
    db_port = int(os.getenv('DB_PORT', 3306))
    
    print(f"   Host: {db_host}")
    print(f"   Database: {db_name}")
    print(f"   User: {db_user}")
    print(f"   Password: {'*' * len(db_password) if db_password else '(VIDE - PROBLEME!)'}")
    print(f"   Port: {db_port}")
    
    if not db_password:
        print("\n   [!] PROBLEME PRINCIPAL: Le mot de passe MySQL est vide!")
        print("   Modifiez le fichier .env et ajoutez votre mot de passe:")
        print("   DB_PASSWORD=votre_mot_de_passe")
        return False
    
    # 4. Tester la connexion MySQL
    print("\n[4] Test de connexion a MySQL...")
    try:
        import mysql.connector
        from mysql.connector import Error
        
        # Test 1: Connexion sans base de données
        print("   Test 1: Connexion au serveur MySQL (sans base)...")
        try:
            conn = mysql.connector.connect(
                host=db_host,
                user=db_user,
                password=db_password,
                port=db_port
            )
            if conn.is_connected():
                print("   [OK] Connexion au serveur MySQL reussie!")
                
                # Vérifier si la base existe
                cursor = conn.cursor()
                cursor.execute("SHOW DATABASES")
                databases = [db[0] for db in cursor.fetchall()]
                
                if db_name in databases:
                    print(f"   [OK] Base de donnees '{db_name}' existe")
                else:
                    print(f"   [!] Base de donnees '{db_name}' n'existe pas")
                    print(f"   Solution: python scripts/setup_database.py")
                
                cursor.close()
                conn.close()
            else:
                print("   [ERREUR] Connexion echouee")
                return False
        except Error as e:
            print(f"   [ERREUR] Impossible de se connecter au serveur MySQL")
            print(f"   Message: {e}")
            print("\n   Causes possibles:")
            print("   1. MySQL n'est pas demarre")
            print("   2. Mot de passe incorrect")
            print("   3. Port 3306 bloque par le firewall")
            print("   4. MySQL ecoute sur un autre port")
            return False
        
        # Test 2: Connexion avec la base de données
        print("\n   Test 2: Connexion a la base de donnees...")
        try:
            conn = mysql.connector.connect(
                host=db_host,
                database=db_name,
                user=db_user,
                password=db_password,
                port=db_port
            )
            if conn.is_connected():
                print(f"   [OK] Connexion a la base '{db_name}' reussie!")
                
                # Vérifier les tables
                cursor = conn.cursor()
                cursor.execute("SHOW TABLES")
                tables = [table[0] for table in cursor.fetchall()]
                
                if tables:
                    print(f"   [OK] Tables trouvees: {len(tables)}")
                    for table in tables:
                        print(f"      - {table}")
                else:
                    print("   [!] Aucune table trouvee")
                    print("   Solution: python scripts/setup_database.py")
                
                cursor.close()
                conn.close()
                print("\n" + "=" * 60)
                print("[SUCCES] La base de donnees est correctement configuree!")
                print("=" * 60)
                return True
            else:
                print("   [ERREUR] Connexion echouee")
                return False
        except Error as e:
            print(f"   [ERREUR] Impossible de se connecter a la base '{db_name}'")
            print(f"   Message: {e}")
            if "Unknown database" in str(e):
                print("\n   Solution: python scripts/setup_database.py")
            return False
            
    except Exception as e:
        print(f"   [ERREUR] Erreur inattendue: {e}")
        return False

if __name__ == "__main__":
    success = diagnose()
    sys.exit(0 if success else 1)


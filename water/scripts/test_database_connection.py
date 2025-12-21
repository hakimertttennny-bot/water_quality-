"""
Script pour tester la connexion à la base de données
"""
import sys
import os

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.database import WaterQualityDB

def test_connection():
    """Tester la connexion à la base de données"""
    print("=" * 60)
    print("TEST DE CONNEXION A LA BASE DE DONNEES")
    print("=" * 60)
    
    # Vérifier si .env existe
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    if not os.path.exists(env_path):
        print("\n[!] Le fichier .env n'existe pas!")
        print(f"   Creez-le avec: python scripts/create_env_file.py")
        print("\n   Ou creez manuellement le fichier .env avec:")
        print("   DB_HOST=localhost")
        print("   DB_NAME=water_quality_db")
        print("   DB_USER=root")
        print("   DB_PASSWORD=votre_mot_de_passe")
        print("   DB_PORT=3306")
        return False
    
    print("\n[INFO] Configuration actuelle:")
    db = WaterQualityDB()
    print(f"   Host: {db.config['host']}")
    print(f"   Database: {db.config['database']}")
    print(f"   User: {db.config['user']}")
    print(f"   Password: {'*' * len(db.config['password']) if db.config['password'] else '(vide)'}")
    print(f"   Port: {db.config['port']}")
    
    print("\n[TEST] Tentative de connexion...")
    if db.connect():
        print("[OK] Connexion reussie!")
        
        # Tester les tables
        print("\n[INFO] Verification des tables...")
        try:
            cursor = db.connection.cursor()
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            if tables:
                print(f"   Tables trouvees: {len(tables)}")
                for table in tables:
                    print(f"   - {table[0]}")
            else:
                print("   [!] Aucune table trouvee. Executez: python scripts/setup_database.py")
            
            cursor.close()
        except Exception as e:
            print(f"   [!] Erreur lors de la verification des tables: {e}")
        
        db.disconnect()
        return True
    else:
        print("[ERREUR] Echec de la connexion")
        print("\n[ASTUCE] Solutions possibles:")
        print("   1. Verifiez que MySQL est demarre")
        print("   2. Verifiez le mot de passe dans .env")
        print("   3. Verifiez que le port 3306 est accessible")
        print("   4. Essayez de vous connecter avec: mysql -u root -p")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)


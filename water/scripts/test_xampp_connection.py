"""
Script pour tester la connexion MySQL avec XAMPP (souvent sans mot de passe)
"""
import sys
import os

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def test_xampp_connection():
    """Tester différentes configurations pour XAMPP MySQL"""
    print("=" * 60)
    print("TEST DE CONNEXION MYSQL XAMPP")
    print("=" * 60)
    
    import mysql.connector
    from mysql.connector import Error
    
    # Configurations à tester (XAMPP utilise souvent pas de mot de passe)
    configs_to_test = [
        {"name": "Sans mot de passe (XAMPP par defaut)", "password": ""},
        {"name": "Mot de passe 'root'", "password": "root"},
        {"name": "Mot de passe vide avec user root", "password": ""},
    ]
    
    print("\n[INFO] XAMPP MySQL utilise souvent un mot de passe VIDE pour root")
    print("       Testons differentes configurations...\n")
    
    for config in configs_to_test:
        print(f"\n[TEST] {config['name']}...")
        try:
            conn = mysql.connector.connect(
                host='localhost',
                user='root',
                password=config['password'],
                port=3306
            )
            
            if conn.is_connected():
                print(f"   [OK] Connexion reussie avec mot de passe: '{config['password']}'")
                
                # Vérifier si la base existe
                cursor = conn.cursor()
                cursor.execute("SHOW DATABASES")
                databases = [db[0] for db in cursor.fetchall()]
                
                if 'water_quality_db' in databases:
                    print("   [OK] Base de donnees 'water_quality_db' existe")
                else:
                    print("   [!] Base de donnees 'water_quality_db' n'existe pas")
                    print("       Executez: python scripts/setup_database.py")
                
                cursor.close()
                conn.close()
                
                # Mettre à jour le fichier .env avec le bon mot de passe
                print(f"\n[ACTION] Mise a jour du fichier .env avec le mot de passe trouve...")
                update_env_file(config['password'])
                
                print("\n" + "=" * 60)
                print("[SUCCES] Configuration trouvee et appliquee!")
                print("=" * 60)
                return True
                
        except Error as e:
            print(f"   [ECHEC] {str(e)[:100]}")
            continue
        except Exception as e:
            print(f"   [ERREUR] {str(e)[:100]}")
            continue
    
    print("\n" + "=" * 60)
    print("[ECHEC] Aucune configuration n'a fonctionne")
    print("=" * 60)
    print("\n[ASTUCE] Essayez de vous connecter manuellement avec:")
    print("   mysql -u root -p")
    print("   (Appuyez sur Entree si pas de mot de passe)")
    return False

def update_env_file(password):
    """Mettre à jour le fichier .env avec le mot de passe"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    water_dir = os.path.dirname(script_dir)
    env_path = os.path.join(water_dir, '.env')
    
    try:
        # Lire le fichier
        with open(env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Mettre à jour DB_PASSWORD
        updated_lines = []
        for line in lines:
            if line.startswith('DB_PASSWORD='):
                updated_lines.append(f'DB_PASSWORD={password}\n')
            else:
                updated_lines.append(line)
        
        # Écrire le fichier
        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(updated_lines)
        
        print(f"   [OK] Fichier .env mis a jour: DB_PASSWORD={password if password else '(vide)'}")
    except Exception as e:
        print(f"   [!] Impossible de mettre a jour .env: {e}")
        print(f"   Modifiez manuellement: DB_PASSWORD={password}")

if __name__ == "__main__":
    success = test_xampp_connection()
    if success:
        print("\n[ETAPE SUIVANTE] Testez maintenant avec:")
        print("   python scripts/test_database_connection.py")
    sys.exit(0 if success else 1)


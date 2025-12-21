"""
Script pour configurer le mot de passe MySQL dans .env
"""
import sys
import os

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

def fix_password():
    """Configurer le mot de passe MySQL"""
    print("=" * 60)
    print("CONFIGURATION DU MOT DE PASSE MYSQL")
    print("=" * 60)
    
    # Chemin vers .env
    script_dir = os.path.dirname(os.path.abspath(__file__))
    water_dir = os.path.dirname(script_dir)
    env_path = os.path.join(water_dir, '.env')
    
    if not os.path.exists(env_path):
        print(f"\n[ERREUR] Fichier .env non trouve: {env_path}")
        print("Creation du fichier .env...")
        env_content = """# Configuration de la base de données MySQL
DB_HOST=localhost
DB_NAME=water_quality_db
DB_USER=root
DB_PASSWORD=
DB_PORT=3306
"""
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(env_content)
        print(f"[OK] Fichier .env cree: {env_path}")
    
    # Lire le fichier actuel
    with open(env_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Demander le mot de passe
    print("\nEntrez votre mot de passe MySQL (appuyez sur Entree si pas de mot de passe):")
    password = input("Mot de passe: ").strip()
    
    # Mettre à jour le fichier
    updated_lines = []
    password_updated = False
    
    for line in lines:
        if line.startswith('DB_PASSWORD='):
            updated_lines.append(f'DB_PASSWORD={password}\n')
            password_updated = True
        else:
            updated_lines.append(line)
    
    if not password_updated:
        # Ajouter la ligne si elle n'existe pas
        updated_lines.append(f'DB_PASSWORD={password}\n')
    
    # Écrire le fichier mis à jour
    with open(env_path, 'w', encoding='utf-8') as f:
        f.writelines(updated_lines)
    
    print(f"\n[OK] Fichier .env mis a jour: {env_path}")
    print(f"     DB_PASSWORD={'*' * len(password) if password else '(vide)'}")
    
    if password:
        print("\n[INFO] Testez maintenant la connexion avec:")
        print("       python scripts/test_database_connection.py")
    else:
        print("\n[ATTENTION] Le mot de passe est vide.")
        print("Si MySQL n'a pas de mot de passe, c'est OK.")
        print("Sinon, modifiez manuellement le fichier .env")

if __name__ == "__main__":
    try:
        fix_password()
    except KeyboardInterrupt:
        print("\n\nAnnule.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERREUR] {e}")
        sys.exit(1)


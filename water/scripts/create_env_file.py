"""
Script pour créer le fichier .env avec les paramètres de base de données
"""
import os
import sys

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

def create_env_file():
    """Créer le fichier .env avec les valeurs par défaut"""
    env_content = """# Configuration de la base de données MySQL
DB_HOST=localhost
DB_NAME=water_quality_db
DB_USER=root
DB_PASSWORD=
DB_PORT=3306
"""
    
    # Chemin vers le fichier .env (dans le dossier parent water/)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    water_dir = os.path.dirname(script_dir)
    env_path = os.path.join(water_dir, '.env')
    
    if os.path.exists(env_path):
        print(f"[!] Le fichier .env existe deja: {env_path}")
        response = input("Voulez-vous le remplacer? (o/n): ")
        if response.lower() != 'o':
            print("Annule.")
            return False
    
    try:
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(env_content)
        print(f"[OK] Fichier .env cree: {env_path}")
        print("\n[!] IMPORTANT: Modifiez le fichier .env et ajoutez votre mot de passe MySQL:")
        print(f"   DB_PASSWORD=votre_mot_de_passe")
        return True
    except Exception as e:
        print(f"[ERREUR] Erreur lors de la creation du fichier .env: {e}")
        return False

if __name__ == "__main__":
    create_env_file()


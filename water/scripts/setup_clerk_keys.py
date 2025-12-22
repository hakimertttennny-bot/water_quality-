"""
Script pour configurer les clés Clerk dans le fichier .env
"""
import sys
import os

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

def setup_clerk_keys():
    """Configurer les clés Clerk"""
    print("=" * 60)
    print("CONFIGURATION DES CLES CLERK")
    print("=" * 60)
    
    # Chemin vers .env
    script_dir = os.path.dirname(os.path.abspath(__file__))
    water_dir = os.path.dirname(script_dir)
    env_path = os.path.join(water_dir, '.env')
    
    # Clé publique fournie
    publishable_key = "pk_test_Z2FtZS1yb2Jpbi0xOS5jbGVyay5hY2NvdW50cy5kZXYk"
    
    print(f"\n[INFO] Clé publique détectée: {publishable_key[:20]}...")
    print(f"       Chemin du fichier .env: {env_path}")
    
    # Lire le fichier actuel s'il existe
    env_lines = []
    clerk_keys_updated = {
        'CLERK_PUBLISHABLE_KEY': False,
        'CLERK_SECRET_KEY': False,
        'CLERK_WEBHOOK_SECRET': False
    }
    
    if os.path.exists(env_path):
        print(f"\n[INFO] Lecture du fichier .env existant...")
        with open(env_path, 'r', encoding='utf-8') as f:
            env_lines = f.readlines()
        
        # Vérifier si les clés existent déjà
        for i, line in enumerate(env_lines):
            for key in clerk_keys_updated.keys():
                if line.startswith(f'{key}='):
                    clerk_keys_updated[key] = True
                    break
    else:
        print(f"\n[INFO] Création d'un nouveau fichier .env...")
    
    # Demander la clé secrète
    print("\n[CONFIGURATION] Entrez votre clé secrète Clerk (sk_test_...):")
    print("   (Appuyez sur Entree si vous ne l'avez pas encore)")
    secret_key = input("   CLERK_SECRET_KEY: ").strip()
    
    # Demander le secret webhook (optionnel)
    print("\n[CONFIGURATION] Entrez votre secret webhook Clerk (whsec_...) [optionnel]:")
    webhook_secret = input("   CLERK_WEBHOOK_SECRET: ").strip()
    
    # Mettre à jour ou ajouter les clés
    updated_lines = []
    keys_found = set()
    
    for line in env_lines:
        line_stripped = line.strip()
        if line_stripped.startswith('CLERK_PUBLISHABLE_KEY='):
            updated_lines.append(f'CLERK_PUBLISHABLE_KEY={publishable_key}\n')
            keys_found.add('CLERK_PUBLISHABLE_KEY')
        elif line_stripped.startswith('CLERK_SECRET_KEY='):
            if secret_key:
                updated_lines.append(f'CLERK_SECRET_KEY={secret_key}\n')
            else:
                updated_lines.append(line)  # Garder l'ancienne valeur
            keys_found.add('CLERK_SECRET_KEY')
        elif line_stripped.startswith('CLERK_WEBHOOK_SECRET='):
            if webhook_secret:
                updated_lines.append(f'CLERK_WEBHOOK_SECRET={webhook_secret}\n')
            else:
                updated_lines.append(line)  # Garder l'ancienne valeur
            keys_found.add('CLERK_WEBHOOK_SECRET')
        else:
            updated_lines.append(line)
    
    # Ajouter les clés manquantes
    if 'CLERK_PUBLISHABLE_KEY' not in keys_found:
        updated_lines.append(f'\n# Configuration Clerk\n')
        updated_lines.append(f'CLERK_PUBLISHABLE_KEY={publishable_key}\n')
    
    if 'CLERK_SECRET_KEY' not in keys_found and secret_key:
        updated_lines.append(f'CLERK_SECRET_KEY={secret_key}\n')
    
    if 'CLERK_WEBHOOK_SECRET' not in keys_found and webhook_secret:
        updated_lines.append(f'CLERK_WEBHOOK_SECRET={webhook_secret}\n')
    
    # Écrire le fichier
    with open(env_path, 'w', encoding='utf-8') as f:
        f.writelines(updated_lines)
    
    print(f"\n[OK] Fichier .env mis a jour: {env_path}")
    print(f"     CLERK_PUBLISHABLE_KEY={publishable_key[:30]}...")
    if secret_key:
        print(f"     CLERK_SECRET_KEY={'*' * len(secret_key)}")
    if webhook_secret:
        print(f"     CLERK_WEBHOOK_SECRET={'*' * len(webhook_secret)}")
    
    print("\n[ASTUCE] Pour utiliser ces variables dans le service:")
    print("   1. Redemarrez le service clerk-auth")
    print("   2. Ou configurez-les dans docker-compose.microservices.yml")
    print("\n[INFO] Testez le service avec:")
    print("   python services/clerk-auth/main.py")

if __name__ == "__main__":
    try:
        setup_clerk_keys()
    except KeyboardInterrupt:
        print("\n\nAnnule.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERREUR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


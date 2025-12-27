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
    
    # Clés fournies
    publishable_key = "pk_test_Z2FtZS1yb2Jpbi0xOS5jbGVyay5hY2NvdW50cy5kZXYk"
    secret_key = "sk_test_YfZTyYQDBkv9oCKKRT7aM53ycVbgGV5urqlEIcbRct"
    org_id = "org_37ALldWEOTdgW9uMcWVylmNeMqv"
    
    print(f"\n[INFO] Clés Clerk détectées:")
    print(f"       - Organisation ID: {org_id}")
    print(f"       - Publishable Key: {publishable_key[:30]}...")
    print(f"       - Secret Key: {'*' * 20}...")
    print(f"       Chemin du fichier .env: {env_path}")
    
    # Lire le fichier actuel s'il existe
    env_lines = []
    clerk_keys_updated = {
        'CLERK_ORG_ID': False,
        'CLERK_PUBLISHABLE_KEY': False,
        'CLERK_SECRET_KEY': False,
        'CLERK_ENABLED': False,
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
    
    # Demander le secret webhook (optionnel)
    print("\n[CONFIGURATION] Entrez votre secret webhook Clerk (whsec_...) [optionnel]:")
    print("   (Appuyez sur Entree pour ignorer)")
    
    # Demander le secret webhook (optionnel)
    webhook_secret = input("   CLERK_WEBHOOK_SECRET: ").strip()
    
    # Mettre à jour ou ajouter les clés
    updated_lines = []
    keys_found = set()
    in_clerk_section = False
    
    for line in env_lines:
        line_stripped = line.strip()
        
        # Détecter la section Clerk
        if '# Configuration Clerk' in line or '# Clerk' in line or 'CLERK_ORG_ID' in line:
            in_clerk_section = True
        
        # Mettre à jour les clés existantes
        if line_stripped.startswith('CLERK_ORG_ID='):
            updated_lines.append(f'CLERK_ORG_ID={org_id}\n')
            keys_found.add('CLERK_ORG_ID')
        elif line_stripped.startswith('CLERK_PUBLISHABLE_KEY='):
            updated_lines.append(f'CLERK_PUBLISHABLE_KEY={publishable_key}\n')
            keys_found.add('CLERK_PUBLISHABLE_KEY')
        elif line_stripped.startswith('CLERK_SECRET_KEY='):
            updated_lines.append(f'CLERK_SECRET_KEY={secret_key}\n')
            keys_found.add('CLERK_SECRET_KEY')
        elif line_stripped.startswith('CLERK_ENABLED='):
            updated_lines.append(f'CLERK_ENABLED=true\n')
            keys_found.add('CLERK_ENABLED')
        elif line_stripped.startswith('CLERK_WEBHOOK_SECRET='):
            if webhook_secret:
                updated_lines.append(f'CLERK_WEBHOOK_SECRET={webhook_secret}\n')
            else:
                updated_lines.append(line)  # Garder l'ancienne valeur
            keys_found.add('CLERK_WEBHOOK_SECRET')
        else:
            updated_lines.append(line)
    
    # Ajouter les clés manquantes dans une section dédiée
    if not any(key in keys_found for key in ['CLERK_ORG_ID', 'CLERK_PUBLISHABLE_KEY', 'CLERK_SECRET_KEY']):
        # Trouver où insérer la section Clerk
        insert_index = len(updated_lines)
        for i, line in enumerate(updated_lines):
            if line.startswith('#') and ('Database' in line or 'Service' in line or 'Configuration' in line):
                insert_index = i
                break
        
        clerk_section = [
            '\n# ============================================\n',
            '# Configuration Clerk\n',
            '# ============================================\n',
            f'CLERK_ORG_ID={org_id}\n',
            f'CLERK_PUBLISHABLE_KEY={publishable_key}\n',
            f'CLERK_SECRET_KEY={secret_key}\n',
            'CLERK_ENABLED=true\n',
            'CLERK_AUTH_SERVICE_HOST=localhost\n',
            'CLERK_AUTH_SERVICE_PORT=8005\n'
        ]
        
        if webhook_secret:
            clerk_section.append(f'CLERK_WEBHOOK_SECRET={webhook_secret}\n')
        
        updated_lines.insert(insert_index, ''.join(clerk_section))
    else:
        # Ajouter les clés manquantes individuellement
        if 'CLERK_ORG_ID' not in keys_found:
            # Trouver où insérer
            for i, line in enumerate(updated_lines):
                if line.startswith('CLERK_PUBLISHABLE_KEY='):
                    updated_lines.insert(i, f'CLERK_ORG_ID={org_id}\n')
                    break
        
        if 'CLERK_ENABLED' not in keys_found:
            for i, line in enumerate(updated_lines):
                if line.startswith('CLERK_SECRET_KEY='):
                    updated_lines.insert(i+1, 'CLERK_ENABLED=true\n')
                    break
        
        if webhook_secret and 'CLERK_WEBHOOK_SECRET' not in keys_found:
            for i, line in enumerate(updated_lines):
                if line.startswith('CLERK_ENABLED='):
                    updated_lines.insert(i+1, f'CLERK_WEBHOOK_SECRET={webhook_secret}\n')
                    break
    
    # Écrire le fichier
    with open(env_path, 'w', encoding='utf-8') as f:
        f.writelines(updated_lines)
    
    print(f"\n[OK] Fichier .env mis a jour: {env_path}")
    print(f"\n[CONFIGURATION] Clés configurées:")
    print(f"     CLERK_ORG_ID={org_id}")
    print(f"     CLERK_PUBLISHABLE_KEY={publishable_key[:30]}...")
    print(f"     CLERK_SECRET_KEY={'*' * 30}...")
    print(f"     CLERK_ENABLED=true")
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


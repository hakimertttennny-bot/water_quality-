"""
Script simple pour démarrer le service de notifications
"""
import sys
import os

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# Ajouter le chemin parent au PYTHONPATH
script_dir = os.path.dirname(os.path.abspath(__file__))
water_dir = os.path.dirname(script_dir)
services_dir = os.path.join(water_dir, 'services', 'citizen-notifier')

if __name__ == "__main__":
    print("=" * 60)
    print("DEMARRAGE DU SERVICE DE NOTIFICATIONS")
    print("=" * 60)
    
    service_path = os.path.join(services_dir, 'main.py')
    
    if not os.path.exists(service_path):
        print(f"[ERREUR] Service non trouve: {service_path}")
        sys.exit(1)
    
    print(f"[INFO] Chemin du service: {service_path}")
    print(f"[INFO] Port: 8004")
    print(f"[INFO] Documentation: http://localhost:8004/docs")
    print("=" * 60)
    print("\n[ASTUCE] Appuyez sur Ctrl+C pour arreter le service\n")
    
    # Changer vers le dossier du service
    os.chdir(services_dir)
    
    # Importer et lancer le service
    sys.path.insert(0, services_dir)
    from main import app
    import uvicorn
    
    uvicorn.run(app, host="0.0.0.0", port=8004, log_level="info")


#!/usr/bin/env python3
"""
Script pour créer le fichier .env avec les clés Clerk configurées
"""
import os
from pathlib import Path

def create_env_file():
    """Créer le fichier .env avec les clés Clerk"""
    script_dir = Path(__file__).parent
    env_file = script_dir / '.env'
    
    # Configuration Clerk
    clerk_config = f"""# ============================================
# Configuration Clerk
# ============================================

# Organisation Clerk ID
CLERK_ORG_ID=org_37ALldWEOTdgW9uMcWVylmNeMqv

# Clés API Clerk
CLERK_PUBLISHABLE_KEY=pk_test_Z2FtZS1yb2Jpbi0xOS5jbGVyay5hY2NvdW50cy5kZXYk
CLERK_SECRET_KEY=sk_test_YfZTyYQDBkv9oCKKRT7aM53ycVbgGV5urqlEIcbRct

# Activer l'authentification Clerk
CLERK_ENABLED=true

# Service Clerk Auth
CLERK_AUTH_SERVICE_HOST=localhost
CLERK_AUTH_SERVICE_PORT=8005

# ============================================
# Configuration Base de Données
# ============================================

DB_HOST=localhost
DB_NAME=water_quality_db
DB_USER=root
DB_PASSWORD=rootpassword
DB_PORT=3306

# ============================================
# Configuration des Services Microservices
# ============================================

# Service de Notifications
NOTIFICATION_SERVICE_HOST=localhost
NOTIFICATION_SERVICE_PORT=8004

# Service Data Simulation
DATA_SIMULATION_SERVICE_HOST=localhost
DATA_SIMULATION_SERVICE_PORT=8001

# Service Incident Manager
INCIDENT_MANAGER_SERVICE_HOST=localhost
INCIDENT_MANAGER_SERVICE_PORT=8003

# Service Quality Analysis
QUALITY_ANALYSIS_SERVICE_HOST=localhost
QUALITY_ANALYSIS_SERVICE_PORT=8002
"""
    
    # Vérifier si le fichier existe déjà
    if env_file.exists():
        response = input(f"Le fichier {env_file} existe déjà. Voulez-vous le remplacer? (o/n): ")
        if response.lower() != 'o':
            print("Opération annulée.")
            return
    
    # Créer le fichier
    try:
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write(clerk_config)
        print(f"✅ Fichier .env créé avec succès: {env_file}")
        print("\n📝 Configuration Clerk:")
        print(f"   - Organisation ID: org_37ALldWEOTdgW9uMcWVylmNeMqv")
        print(f"   - Publishable Key: pk_test_Z2FtZS1yb2Jpbi0xOS5jbGVyay5hY2NvdW50cy5kZXYk")
        print(f"   - Secret Key: sk_test_... (configurée)")
        print(f"   - Clerk Enabled: true")
        print("\n🚀 Vous pouvez maintenant démarrer l'application:")
        print("   streamlit run app.py")
    except Exception as e:
        print(f"❌ Erreur lors de la création du fichier .env: {e}")

if __name__ == "__main__":
    create_env_file()


"""
Script pour tester la connexion depuis app.py (simule le comportement de Streamlit)
"""
import sys
import os

# Forcer l'encodage UTF-8 pour Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

def test_app_database():
    """Tester la fonction init_database comme dans app.py"""
    print("=" * 60)
    print("TEST DE LA CONNEXION DEPUIS APP.PY")
    print("=" * 60)
    
    # Simuler la fonction init_database de app.py
    def init_database():
        """Initialize database connection (no cache to allow module reload)"""
        try:
            # Importer depuis shared.database (nouvelle architecture)
            import shared.database as database_module
            importlib.reload(database_module)
            from shared.database import WaterQualityDB
            
            db = WaterQualityDB()
            if db.connect():
                db.create_tables()
                return db
            else:
                return None
        except Exception as e:
            # Afficher l'erreur pour le débogage
            print(f"Erreur lors de l'initialisation de la base de données: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    import importlib
    
    print("\n[TEST] Initialisation de la base de données...")
    db = init_database()
    
    if db is None:
        print("\n[ERREUR] La connexion a echoue")
        print("\n[VERIFICATION] Testons directement...")
        try:
            from shared.database import WaterQualityDB
            db2 = WaterQualityDB()
            print(f"   Config: {db2.config}")
            if db2.connect():
                print("   [OK] Connexion directe reussie!")
                db2.disconnect()
            else:
                print("   [ECHEC] Connexion directe echouee")
        except Exception as e:
            print(f"   [ERREUR] {e}")
        return False
    
    print("[OK] Base de donnees initialisee avec succes!")
    
    # Tester quelques opérations
    print("\n[TEST] Operations de base...")
    try:
        zones = db.get_all_zones()
        print(f"   [OK] Zones trouvees: {len(zones)}")
        
        if not zones.empty:
            print(f"   Exemple: {zones.iloc[0]['zone_name']}")
        
        db.disconnect()
        print("\n" + "=" * 60)
        print("[SUCCES] Tout fonctionne correctement!")
        print("=" * 60)
        return True
    except Exception as e:
        print(f"   [ERREUR] {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_app_database()
    sys.exit(0 if success else 1)


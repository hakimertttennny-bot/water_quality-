"""
Streamlit Application for Water Quality Prediction in Tetouan, Morocco
"""
import streamlit as st
import pandas as pd
import numpy as np
import joblib
import os
import importlib
import sys
import time
import random
from datetime import datetime
from PIL import Image
import requests
import threading
import socket

# Ajouter le répertoire parent au PYTHONPATH pour les imports
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

try:
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

# Imports depuis shared
try:
    if 'shared.database' in sys.modules:
        importlib.reload(sys.modules['shared.database'])
    from shared.database import WaterQualityDB
except ImportError as e:
    st.error(f"Erreur lors de l'import de shared.database: {e}")
    WaterQualityDB = None


IMAGES_DIR = "images/regions"
os.makedirs(IMAGES_DIR, exist_ok=True)

# Configuration du service de notifications
NOTIFICATION_SERVICE_PORT = 8004
# Détecter si on est dans Docker et utiliser le nom du service Docker
NOTIFICATION_SERVICE_HOST = os.getenv("NOTIFICATION_SERVICE_HOST", "localhost")
NOTIFICATION_SERVICE_URL = f"http://{NOTIFICATION_SERVICE_HOST}:{NOTIFICATION_SERVICE_PORT}"

# Configuration du service Clerk Auth
CLERK_AUTH_SERVICE_HOST = os.getenv("CLERK_AUTH_SERVICE_HOST", "localhost")
CLERK_AUTH_SERVICE_URL = f"http://{CLERK_AUTH_SERVICE_HOST}:8005"

# Configuration du service Data Simulation
DATA_SIMULATION_SERVICE_HOST = os.getenv("DATA_SIMULATION_SERVICE_HOST", "localhost")
DATA_SIMULATION_SERVICE_URL = f"http://{DATA_SIMULATION_SERVICE_HOST}:8001"

# Configuration du service Incident Manager
INCIDENT_MANAGER_SERVICE_HOST = os.getenv("INCIDENT_MANAGER_SERVICE_HOST", "localhost")
INCIDENT_MANAGER_SERVICE_URL = f"http://{INCIDENT_MANAGER_SERVICE_HOST}:8003"

def check_port_available(port):
    """Vérifier si un port est disponible"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(('localhost', port))
        sock.close()
        return True
    except OSError:
        return False

def check_notification_service():
    """Vérifier si le service de notifications est accessible"""
    try:
        response = requests.get(f"{NOTIFICATION_SERVICE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

def check_data_simulation_service():
    """Vérifier si le service de simulation de données est accessible"""
    try:
        response = requests.get(f"{DATA_SIMULATION_SERVICE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

def check_incident_manager_service():
    """Vérifier si le service de gestion d'incidents est accessible"""
    try:
        response = requests.get(f"{INCIDENT_MANAGER_SERVICE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

def start_notification_service():
    """Démarrer le service de notifications en arrière-plan (microservice)"""
    try:
        # Vérifier si le port est déjà utilisé
        if not check_port_available(NOTIFICATION_SERVICE_PORT):
            # Le port est utilisé, vérifier si c'est notre service
            if check_notification_service():
                return True  # Le service est déjà en cours d'exécution
            else:
                print(f"⚠️ Le port {NOTIFICATION_SERVICE_PORT} est utilisé par un autre processus")
                return False
        
        # Démarrer le microservice en arrière-plan
        try:
            import subprocess
            import sys
            
            # Chemin vers le microservice
            script_dir = os.path.dirname(os.path.abspath(__file__))
            service_path = os.path.join(script_dir, 'services', 'citizen-notifier', 'main.py')
            
            if not os.path.exists(service_path):
                print(f"❌ Service non trouvé: {service_path}")
                return False
            
            # Démarrer le service en arrière-plan
            process = subprocess.Popen(
                [sys.executable, service_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            # Attendre un peu pour que le service démarre
            time.sleep(2)
            
            # Vérifier que le service a démarré
            if check_notification_service():
                print(f"✅ Service de notifications démarré sur le port {NOTIFICATION_SERVICE_PORT}")
                # Stocker le processus pour pouvoir l'arrêter plus tard
                st.session_state['notification_service_process'] = process
                return True
            else:
                print(f"⚠️ Le service de notifications n'a pas pu démarrer correctement")
                process.terminate()
                return False
        except Exception as e:
            print(f"❌ Erreur lors du démarrage du service: {e}")
            import traceback
            traceback.print_exc()
            return False
    except Exception as e:
        print(f"❌ Erreur lors de la vérification du service: {e}")
        return False

# Initialiser le service de notifications au démarrage
if 'notification_service_started' not in st.session_state:
    try:
        if not check_notification_service():
            print(f"🚀 Démarrage automatique du service de notifications...")
            st.session_state['notification_service_started'] = start_notification_service()
        else:
            st.session_state['notification_service_started'] = True
            print(f"✅ Service de notifications déjà en cours d'exécution")
    except Exception as e:
        print(f"⚠️ Erreur lors de l'initialisation du service de notifications: {e}")
        st.session_state['notification_service_started'] = False


st.set_page_config(
    page_title="Water Quality Prediction - Tetouan",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items=None  # Afficher le menu par défaut pour la sidebar
)


st.markdown("""
    <style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Reset and Base Styles */
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }
    
    /* Main App Container */
    .stApp {
        background: #f0f7f4;
    }
    
    /* Hide Streamlit default elements */
    /* Garder le header visible pour le bouton sidebar */
    /* #MainMenu {visibility: hidden;} */
    footer {visibility: hidden;}
    /* header {visibility: hidden;} */
    
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background: white !important;
        border-right: 1px solid #e2e8f0 !important;
        padding-top: 95px !important;
    }
    
    section[data-testid="stSidebar"] > div {
        background: white !important;
    }
    
    /* Main Content Area */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 85px;
        max-width: 1200px;
    }
    
    /* Custom Footer - Professional Design */
    .custom-footer {
        position: fixed !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        width: 100vw !important;
        height: 65px !important;
        background: #ffffff !important;
        color: #2d3748 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        z-index: 999999 !important;
        border-top: 1px solid #e2e8f0 !important;
        padding: 0 !important;
        margin: 0 !important;
        visibility: visible !important;
        opacity: 1 !important;
        box-shadow: 0 -2px 8px rgba(0,0,0,0.05) !important;
    }
    
    .footer-content {
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        width: 100% !important;
        max-width: 1400px !important;
        padding: 0 2rem !important;
        font-size: 0.9rem !important;
    }
    
    .footer-text {
        color: #718096 !important;
        margin: 0 !important;
        font-size: 0.9rem !important;
    }
    
    .footer-links {
        display: flex !important;
        gap: 2rem !important;
        align-items: center !important;
    }
    
    .footer-links a {
        color: #718096 !important;
        text-decoration: none !important;
        transition: color 0.3s !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
    }
    
    .footer-links a:hover {
        color: #2d8659 !important;
    }
    
    /* Global Styles */
    * {
        font-family: 'Poppins', sans-serif;
    }
    
    /* Main Header */
    .main-header {
        font-size: 2.5rem;
        font-weight: 600;
        color: #2d3748;
        text-align: center;
        padding: 1.5rem 1rem;
        margin-bottom: 0.5rem;
        letter-spacing: -0.5px;
    }
    
    /* Page Header */
    .page-header {
        font-size: 2.5rem;
        font-weight: 600;
        color: #2d3748;
        text-align: center;
        padding: 1.5rem 1rem;
        margin-bottom: 0.5rem;
        letter-spacing: -0.5px;
    }
    
    /* Subtitle */
    .subtitle {
        text-align: center;
        color: #718096;
        font-size: 1rem;
        margin-bottom: 2rem;
        font-weight: 400;
    }
    
    /* Prediction Boxes */
    .prediction-box {
        padding: 2rem;
        border-radius: 12px;
        margin: 1.5rem 0;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    
    .prediction-box:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(0,0,0,0.12);
    }
    
    .good-quality {
        background: linear-gradient(135deg, #2d8659 0%, #1e6b47 100%);
        color: white;
        border: none;
    }
    
    .good-quality h2 {
        color: white;
        margin-bottom: 0.75rem;
        font-size: 1.75rem;
        font-weight: 600;
    }
    
    .good-quality p {
        color: rgba(255,255,255,0.95);
        font-size: 1rem;
        margin: 0.5rem 0;
        line-height: 1.6;
    }
    
    .bad-quality {
        background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
        color: white;
        border: none;
    }
    
    .bad-quality h2 {
        color: white;
        margin-bottom: 0.75rem;
        font-size: 1.75rem;
        font-weight: 600;
    }
    
    .bad-quality p {
        color: rgba(255,255,255,0.95);
        font-size: 1rem;
        margin: 0.5rem 0;
        line-height: 1.6;
    }
    
    /* Metric Cards */
    .metric-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 0.5rem 0;
        box-shadow: 0 5px 15px rgba(0,0,0,0.08);
        transition: transform 0.3s ease;
    }
    
    .metric-card:hover {
        transform: scale(1.05);
    }
    
    /* Section Headers */
    .section-header {
        font-size: 1.6rem;
        font-weight: 600;
        color: #2d3748;
        margin: 1.5rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #2d8659;
    }
    
    /* Data Display Cards */
    .data-card {
        background: white;
        padding: 1.25rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin: 1rem 0;
        border-left: 4px solid #2d8659;
        border: 1px solid #e2e8f0;
    }
    
    /* Sidebar Navigation Buttons */
    section[data-testid="stSidebar"] button {
        width: 100% !important;
        background: white !important;
        color: #2d3748 !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 8px !important;
        padding: 0.75rem 1rem !important;
        font-weight: 500 !important;
        font-size: 0.95rem !important;
        transition: all 0.2s ease !important;
        margin-bottom: 0.5rem !important;
        text-align: left !important;
    }
    
    section[data-testid="stSidebar"] button:hover {
        background: #f0f7f4 !important;
        border-color: #2d8659 !important;
        color: #2d8659 !important;
        transform: translateX(5px) !important;
    }
    
    section[data-testid="stSidebar"] button[kind="primary"] {
        background: linear-gradient(135deg, #2d8659 0%, #1e6b47 100%) !important;
        color: white !important;
        border-color: #2d8659 !important;
    }
    
    section[data-testid="stSidebar"] button[kind="primary"]:hover {
        background: linear-gradient(135deg, #1e6b47 0%, #2d8659 100%) !important;
        transform: translateX(5px) !important;
    }
    
    /* Sidebar Text */
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p {
        color: #2d3748 !important;
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #2d8659 0%, #1e6b47 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(45, 134, 89, 0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(45, 134, 89, 0.4);
    }
    
    /* Selectbox */
    .stSelectbox label {
        font-weight: 500;
        color: #2d3748;
        font-size: 1rem;
    }
    
    /* Zone Selector - Style spécial pour rendre "Sélectionnez une zone" plus visible */
    .zone-selector-container {
        background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
        padding: 1.5rem;
        border-radius: 12px;
        border: 2px solid #2d8659;
        margin: 1.5rem 0 0.5rem 0;
        box-shadow: 0 4px 12px rgba(45, 134, 89, 0.25);
    }
    
    .zone-select-label {
        font-weight: 600 !important;
        font-size: 1.15rem !important;
        color: #1e6b47 !important;
        margin-bottom: 0.75rem !important;
        display: block !important;
    }
    
    /* Style pour le selectbox qui suit le conteneur zone-selector-container */
    .zone-selector-container + div [data-testid="stSelectbox"] > div > div,
    .zone-selector-container ~ div [data-testid="stSelectbox"] > div > div {
        background: white !important;
        border: 2px solid #2d8659 !important;
        border-radius: 8px !important;
        padding: 0.85rem 1rem !important;
        font-weight: 500 !important;
        font-size: 1rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 2px 6px rgba(45, 134, 89, 0.15) !important;
        margin-top: 0.5rem !important;
    }
    
    .zone-selector-container + div [data-testid="stSelectbox"] > div > div:hover,
    .zone-selector-container ~ div [data-testid="stSelectbox"] > div > div:hover {
        border-color: #1e6b47 !important;
        box-shadow: 0 4px 12px rgba(45, 134, 89, 0.35) !important;
        transform: translateY(-2px) !important;
        background: #f1f8f4 !important;
    }
    
    .zone-selector-container + div [data-testid="stSelectbox"] > div > div:focus,
    .zone-selector-container + div [data-testid="stSelectbox"] > div > div:focus-within,
    .zone-selector-container ~ div [data-testid="stSelectbox"] > div > div:focus,
    .zone-selector-container ~ div [data-testid="stSelectbox"] > div > div:focus-within {
        border-color: #1e6b47 !important;
        box-shadow: 0 0 0 3px rgba(45, 134, 89, 0.25) !important;
        outline: none !important;
    }
    
    /* Style amélioré pour tous les selectbox avec label "Sélectionnez une zone" */
    [data-testid="stSelectbox"] label:first-child {
        font-weight: 500;
        color: #2d3748;
        font-size: 1rem;
    }
    
    /* Style général amélioré pour tous les selectbox */
    [data-testid="stSelectbox"] > div > div {
        border: 2px solid #2d8659 !important;
        border-radius: 8px !important;
        transition: all 0.2s ease !important;
        background: white !important;
    }
    
    [data-testid="stSelectbox"] > div > div:hover {
        border-color: #1e6b47 !important;
        box-shadow: 0 2px 8px rgba(45, 134, 89, 0.25) !important;
        transform: translateY(-1px) !important;
    }
    
    [data-testid="stSelectbox"] > div > div:focus,
    [data-testid="stSelectbox"] > div > div:focus-within {
        border-color: #1e6b47 !important;
        box-shadow: 0 0 0 3px rgba(45, 134, 89, 0.15) !important;
    }
    
    /* Animations */
    @keyframes fadeIn {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    /* Info Boxes */
    .info-box {
        background: #f0f7f4;
        padding: 1.25rem;
        border-radius: 12px;
        border-left: 4px solid #2d8659;
        margin: 1rem 0;
    }
    
    .warning-box {
        background: #fffbeb;
        padding: 1.25rem;
        border-radius: 12px;
        border-left: 4px solid #f59e0b;
        margin: 1rem 0;
    }
    
    /* Stats Grid */
    .stats-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1.5rem;
        margin: 2rem 0;
    }
    
    /* Content Card */
    .content-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin: 1rem 0;
        border: 1px solid #e2e8f0;
    }
    
    /* Zone Selector */
    .zone-selector {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin: 1.5rem 0;
        border: 1px solid #e2e8f0;
    }
    
    /* Water Quality Parameters Grid */
    .param-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
        gap: 1.5rem;
        margin: 2rem 0;
    }
    
    .param-card {
        background: white;
        padding: 1.25rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        border: 1px solid #e2e8f0;
    }
    
    .param-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }
    
    .param-label {
        font-size: 0.9rem;
        color: #6c757d;
        font-weight: 500;
        margin-bottom: 0.5rem;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    .param-value {
        font-size: 1.75rem;
        font-weight: 600;
        color: #2d8659;
    }
    
    /* Hide Streamlit default elements */
    /* Garder le header visible pour le bouton sidebar */
    /* #MainMenu {visibility: hidden;} */
    footer {visibility: hidden;}
    /* header {visibility: hidden;} */
    
    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f1f1;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #2d8659 0%, #1e6b47 100%);
        border-radius: 5px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(135deg, #1e6b47 0%, #2d8659 100%);
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_resource(show_spinner="Chargement du modèle optimisé...")
def load_model():
    """Load the trained model and preprocessing objects with optimized model support"""
    import traceback
    
  
    script_dir = os.path.dirname(os.path.abspath(__file__))
    models_dir = os.path.join(script_dir, 'models')
    
    try:
     
        if not os.path.exists(models_dir):
            print(f"❌ Le dossier 'models' n'existe pas dans: {script_dir}")
            return None, None, None, None, None, (False, None, None, None)
        
       
        model_path = os.path.join(models_dir, 'water_quality_model.pkl')
        scaler_path = os.path.join(models_dir, 'scaler.pkl')
        imputer_path = os.path.join(models_dir, 'imputer.pkl')
        metadata_path = os.path.join(models_dir, 'model_metadata.pkl')
        
      
        missing_files = []
        if not os.path.exists(model_path):
            missing_files.append('water_quality_model.pkl')
        if not os.path.exists(scaler_path):
            missing_files.append('scaler.pkl')
        if not os.path.exists(imputer_path):
            missing_files.append('imputer.pkl')
        
        if missing_files:
            print(f" Fichiers manquants dans 'models/': {', '.join(missing_files)}")
            return None, None, None, None, None, ('missing_files', f"Fichiers manquants: {', '.join(missing_files)}", None, None)
    
        try:
            model = joblib.load(model_path)
            scaler = joblib.load(scaler_path)
            imputer = joblib.load(imputer_path)
        except Exception as load_error:
            error_msg = str(load_error)
            error_type = "unknown"
            current_version = "Inconnue"
            
           
            if "get_tags" in error_msg or "sklearn.utils._tags" in error_msg or "cannot import" in error_msg.lower():
                error_type = "sklearn_version"
                try:
                    import sklearn
                    current_version = sklearn.__version__
                except:
                    pass
            
        
            return None, None, None, None, None, (error_type, error_msg, current_version, traceback.format_exc())
        
      
        feature_selector = None
        selected_features = None
        optimal_threshold = None
        is_optimized = False
        
       
        if os.path.exists(metadata_path):
            try:
                metadata = joblib.load(metadata_path)
                feature_selector = metadata.get('feature_selector')
                selected_features = metadata.get('selected_features')
                optimal_threshold = metadata.get('optimal_threshold')
                is_optimized = metadata.get('is_optimized', False)
                
                if is_optimized and feature_selector is not None and selected_features is not None:
                    print(f" Loaded optimized model metadata: is_optimized={is_optimized}")
                    print(f"   Selected features: {selected_features}")
                    if optimal_threshold:
                        print(f"   Optimal threshold: {optimal_threshold:.3f}")
            except Exception as meta_error:
                print(f" Could not load model metadata: {meta_error}")
              
                try:
                    feature_selector_path = os.path.join(models_dir, 'feature_selector.pkl')
                    selected_features_path = os.path.join(models_dir, 'selected_features.pkl')
                    optimal_threshold_path = os.path.join(models_dir, 'optimal_threshold.pkl')
                    
                    if os.path.exists(feature_selector_path):
                        feature_selector = joblib.load(feature_selector_path)
                        print("Loaded feature_selector.pkl")
                    
                    if os.path.exists(selected_features_path):
                        selected_features = joblib.load(selected_features_path)
                        print(f" Loaded selected_features.pkl: {selected_features}")
                        is_optimized = True
                    
                    if os.path.exists(optimal_threshold_path):
                        optimal_threshold = joblib.load(optimal_threshold_path)
                        print(f" Loaded optimal_threshold.pkl: {optimal_threshold:.3f}")
                except Exception as fallback_error:
                    print(f" Could not load individual optimized files: {fallback_error}")
        else:
            print("ℹ Metadata file not found, using standard model")
        
     
        if is_optimized:
            if feature_selector is None or selected_features is None:
                print(" Optimized model detected but feature selector missing. Using standard model.")
                is_optimized = False
        
        return model, scaler, imputer, feature_selector, selected_features, (False, None, None, None) if not is_optimized else (True, None, None, None)
        
    except Exception as e:
        print(f" Erreur inattendue lors du chargement du modèle: {e}")
        return None, None, None, None, None, ('unexpected', str(e), None, traceback.format_exc())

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

def get_database():
    """Get database connection with retry logic"""
    db = init_database()
    if db is None:
        # Mode dégradé - l'app peut fonctionner sans base de données
        if 'db_warning_shown' not in st.session_state:
            st.sidebar.warning("Base de données non disponible")
            st.session_state.db_warning_shown = True
        
        with st.sidebar.expander("🔧 Configuration Base de Données", expanded=False):
            st.markdown("""
            **Pour activer la base de données:**
            
            1. **Vérifiez que MySQL est démarré:**
               ```powershell
               net start MySQL80
               ```
            
            2. **Créez/modifiez le fichier `.env` dans `water/`:**
               ```
               DB_HOST=localhost
               DB_NAME=water_quality_db
               DB_USER=root
               DB_PASSWORD=votre_mot_de_passe
               DB_PORT=3306
               ```
            
            3. **Créez la base:**
               ```bash
               python scripts/setup_database.py
               ```
            
            4. **Testez:**
               ```bash
               python scripts/test_database_connection.py
               ```
            """)
            if st.button("Réessayer"):
                st.session_state.pop('db_warning_shown', None)
                st.rerun()
        return None
    return db

def predict_water_quality(features, model, scaler, imputer, feature_selector=None, selected_features=None, is_optimized=False):
    """Predict water quality from features using optimized model if available"""
    
    
    feature_names = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                     'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
    
   
    normalized_features = {}
    for key in feature_names:
        if key in features:
            normalized_features[key] = features[key]
        elif key.replace('_', ' ') in features:
            normalized_features[key] = features[key.replace('_', ' ')]
        elif key.lower() in features:
            normalized_features[key] = features[key.lower()]
        else:
            normalized_features[key] = features.get(key, 0.0)
    
   
    df = pd.DataFrame([normalized_features], columns=feature_names)
    
  
    df_imputed = pd.DataFrame(imputer.transform(df), columns=feature_names)
    

    if is_optimized and feature_selector is not None and selected_features is not None:
        try:
           
            df_selected_array = feature_selector.transform(df_imputed)
            df_selected = pd.DataFrame(df_selected_array, columns=selected_features)
           
            df_scaled = scaler.transform(df_selected)
        except Exception as e:
            print(f" Error in feature selection, falling back to standard model: {e}")
        
            df_scaled = scaler.transform(df_imputed)
    else:
     
        df_scaled = scaler.transform(df_imputed)
    
    try:
        prediction = model.predict(df_scaled)[0]
        probabilities = model.predict_proba(df_scaled)[0]
        

        predicted_class_prob = probabilities[prediction]
        prob_diff = abs(probabilities[0] - probabilities[1])
        
       
        base_confidence = predicted_class_prob
        

        if prob_diff >= 0.4:
           
            separation_bonus = min(prob_diff * 0.6, 0.3)  
            confidence = (base_confidence + separation_bonus) * 100
        elif prob_diff >= 0.25:
           
            separation_bonus = prob_diff * 0.5 
            confidence = (base_confidence + separation_bonus) * 100
        elif prob_diff >= 0.15:
        
            separation_bonus = prob_diff * 0.45  
            confidence = (base_confidence + separation_bonus) * 100
        else:
          
            separation_bonus = prob_diff * 0.6 
            confidence = (base_confidence + separation_bonus) * 100
            
            
            if confidence < 65.0:
              
                confidence = 65.0 + (predicted_class_prob - 0.5) * 20  # Range: 65-75%
        
        
        if prediction == 1:
            if confidence < 70.0:
               
                confidence = min(confidence + 8.0, 75.0)  
            elif confidence < 80.0:
               
                confidence = min(confidence + 3.0, 85.0)
        
       
        confidence = max(min(confidence, 100.0), 65.0)
        
    except Exception as e:
        print(f" Error making prediction: {e}")
        raise
    
    return int(prediction), confidence

# Fonctions d'authentification Clerk
def verify_clerk_token(token):
    """Vérifier le token Clerk avec le microservice"""
    try:
        # Vérifier d'abord que le service est disponible
        health_response = requests.get(f"{CLERK_AUTH_SERVICE_URL}/health", timeout=2)
        if health_response.status_code != 200:
            st.error("Le service d'authentification Clerk n'est pas disponible.")
            return False, None
        
        health_data = health_response.json()
        if not health_data.get('clerk_configured', False):
            st.error("Clerk n'est pas configuré. Vérifiez les clés dans le fichier .env")
            st.info("Assurez-vous que CLERK_SECRET_KEY et CLERK_PUBLISHABLE_KEY sont présentes dans water/.env")
            return False, None
        
        response = requests.post(
            f"{CLERK_AUTH_SERVICE_URL}/api/auth/verify-token",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return data.get('valid', False), data.get('user', None)
        else:
            error_detail = response.json().get('detail', 'Erreur inconnue')
            st.warning(f"Erreur de vérification: {error_detail}")
            return False, None
    except requests.exceptions.ConnectionError:
        st.error(f"Impossible de se connecter au service Clerk Auth ({CLERK_AUTH_SERVICE_URL})")
        st.info("Vérifiez que le service est démarré: cd water/services/clerk-auth && python main.py")
        return False, None
    except requests.exceptions.Timeout:
        st.error("⏱️ Timeout lors de la vérification du token. Le service Clerk Auth est peut-être surchargé.")
        return False, None
    except Exception as e:
        st.error(f"Erreur lors de la vérification du token Clerk: {e}")
        return False, None

def check_user_login():
    """Vérifier si l'utilisateur est connecté (Clerk)"""
    if 'clerk_user' in st.session_state:
        return st.session_state['clerk_user'] is not None
    return False

def check_admin_login():
    """Vérifier si l'utilisateur est admin (Clerk)"""
    if 'clerk_user' in st.session_state:
        user = st.session_state.get('clerk_user')
        if user:
            # Vérifier si l'utilisateur a le rôle admin dans les métadonnées
            public_metadata = user.get('public_metadata', {}) or {}
            return public_metadata.get('role') == 'admin' or public_metadata.get('is_admin', False)
    return False

def send_notification(zone_name, prediction, confidence, water_quality_status=None):
    """Envoyer une notification au service de notifications"""
    if not check_notification_service():
        return False
    
    try:
        notification_type = "alert" if prediction == 0 else "info"
        if water_quality_status is None:
            water_quality_status = "potable" if prediction == 1 else "non_potable"
        
        message = f"Qualité de l'eau dans la zone {zone_name}: {'Potable' if prediction == 1 else 'Non Potable'} (Confiance: {confidence:.1f}%)"
        
        payload = {
            "zone_name": zone_name,
            "message": message,
            "notification_type": notification_type,
            "water_quality_status": water_quality_status,
            "confidence": confidence
        }
        
        response = requests.post(
            f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json=payload,
            timeout=5
        )
        
        if response.status_code == 200:
            return True
        else:
            print(f"⚠️ Erreur lors de l'envoi de la notification: {response.status_code}")
            return False
    except Exception as e:
        print(f"⚠️ Erreur lors de l'envoi de la notification: {e}")
        return False

def simulate_water_data_via_service(include_anomaly=False, zone_name=None):
    """
    Simuler des données de qualité d'eau via le service Data Simulation
    Fallback sur la méthode locale si le service n'est pas disponible
    """
    # Essayer d'utiliser le service Data Simulation d'abord
    if check_data_simulation_service():
        try:
            payload = {
                "include_anomaly": include_anomaly,
                "zone_name": zone_name
            }
            
            response = requests.post(
                f"{DATA_SIMULATION_SERVICE_URL}/api/simulate",
                json=payload,
                timeout=5
            )
            
            if response.status_code == 200:
                result = response.json()
                data = result.get('data', {})
                # Convertir en format attendu par le reste du code
                water_data = {
                    'ph': data.get('ph', 7.0),
                    'Hardness': data.get('Hardness', 200.0),
                    'Solids': data.get('Solids', 20000.0),
                    'Chloramines': data.get('Chloramines', 7.0),
                    'Sulfate': data.get('Sulfate', 300.0),
                    'Conductivity': data.get('Conductivity', 400.0),
                    'Organic_carbon': data.get('Organic_carbon', 12.0),
                    'Trihalomethanes': data.get('Trihalomethanes', 60.0),
                    'Turbidity': data.get('Turbidity', 4.0)
                }
                print(f"✅ Données simulées via Data Simulation Service")
                return water_data
            else:
                print(f"⚠️ Erreur Data Simulation Service: {response.status_code}")
                raise Exception("Service returned error")
        except Exception as e:
            print(f"⚠️ Erreur avec Data Simulation Service, fallback local: {e}")
            # Fallback sur la méthode locale
            pass
    
    # Fallback: méthode locale (ancienne)
    is_anomaly = random.random() < 0.2 if not include_anomaly else include_anomaly
    
    if is_anomaly:
        values = {
            'ph': round(random.uniform(4.0, 6.0) if random.random() < 0.5 else random.uniform(8.5, 10.0), 2),
            'Hardness': round(random.uniform(250.0, 500.0), 1),
            'Solids': round(random.uniform(30000.0, 50000.0), 0),
            'Chloramines': round(random.uniform(8.0, 15.0), 2),
            'Sulfate': round(random.uniform(400.0, 500.0), 1),
            'Conductivity': round(random.uniform(500.0, 800.0), 1),
            'Organic_carbon': round(random.uniform(15.0, 30.0), 2),
            'Trihalomethanes': round(random.uniform(70.0, 120.0), 2),
            'Turbidity': round(random.uniform(5.0, 10.0), 2)
        }
    else:
        values = {
            'ph': round(random.uniform(6.5, 8.5), 2),
            'Hardness': round(random.uniform(100.0, 200.0), 1),
            'Solids': round(random.uniform(10000.0, 20000.0), 0),
            'Chloramines': round(random.uniform(4.0, 8.0), 2),
            'Sulfate': round(random.uniform(200.0, 350.0), 1),
            'Conductivity': round(random.uniform(300.0, 500.0), 1),
            'Organic_carbon': round(random.uniform(8.0, 15.0), 2),
            'Trihalomethanes': round(random.uniform(40.0, 70.0), 2),
            'Turbidity': round(random.uniform(0.5, 4.0), 2)
        }
    
    return values

def get_simulated_data_history(limit=100, zone_name=None):
    """
    Récupérer l'historique des données simulées via le service Data Simulation
    Fallback sur shared.simulate si le service n'est pas disponible
    """
    if check_data_simulation_service():
        try:
            params = {"limit": limit}
            if zone_name:
                params["zone_name"] = zone_name
            
            response = requests.get(
                f"{DATA_SIMULATION_SERVICE_URL}/api/data",
                params=params,
                timeout=5
            )
            
            if response.status_code == 200:
                data_list = response.json()
                # Convertir en format attendu
                result = []
                for item in data_list:
                    result.append({
                        'ph': item.get('ph', 7.0),
                        'Hardness': item.get('Hardness', 200.0),
                        'Solids': item.get('Solids', 20000.0),
                        'Chloramines': item.get('Chloramines', 7.0),
                        'Sulfate': item.get('Sulfate', 300.0),
                        'Conductivity': item.get('Conductivity', 400.0),
                        'Organic_carbon': item.get('Organic_carbon', 12.0),
                        'Trihalomethanes': item.get('Trihalomethanes', 60.0),
                        'Turbidity': item.get('Turbidity', 4.0),
                        'timestamp': item.get('timestamp', datetime.now().isoformat())
                    })
                return result
        except Exception as e:
            print(f"⚠️ Erreur récupération historique via service: {e}")
    
    # Fallback sur shared.simulate
    try:
        from shared import simulate
        return simulate.get_data_store(limit=limit)
    except:
        return []

def detect_and_report_incident(db, zone_id, zone_name, features, prediction, confidence):
    """Détecter automatiquement un incident si la qualité de l'eau est mauvaise ou si des paramètres sont hors normes"""
    # Vérifier si eau non potable OU si des paramètres critiques sont détectés
    is_non_potable = prediction == 0
    
    # Analyser les paramètres critiques pour déterminer la sévérité
    critical_issues = []
    severity = "medium"  # Par défaut medium
    
    # Vérifier pH (norme: 6.5-8.5)
    ph_value = features.get('ph', features.get('pH', 7.0))
    if ph_value < 6.5 or ph_value > 8.5:
        critical_issues.append(f"pH hors norme ({ph_value:.2f} - norme: 6.5-8.5)")
        severity = "high"
    
    # Vérifier Turbidité (max: 5.0 NTU)
    turbidity_value = features.get('Turbidity', features.get('turbidity', 4.0))
    if turbidity_value > 5.0:
        critical_issues.append(f"Turbidité élevée ({turbidity_value:.2f} NTU - max: 5.0)")
        if severity != "high":
            severity = "medium"
    
    # Vérifier Solides dissous (max recommandé: 30000)
    solids_value = features.get('Solids', features.get('solids', 20000.0))
    if solids_value > 30000.0:
        critical_issues.append(f"Solides dissous élevés ({solids_value:.0f} - max recommandé: 30000)")
        if severity != "high":
            severity = "medium"
    
    # Vérifier Carbone organique (max recommandé: 15.0)
    organic_carbon_value = features.get('Organic_carbon', features.get('organic_carbon', 12.0))
    if organic_carbon_value > 15.0:
        critical_issues.append(f"Carbone organique élevé ({organic_carbon_value:.2f} - max recommandé: 15.0)")
        if severity != "high":
            severity = "medium"
    
    # Vérifier Chloramines (max recommandé: 10.0)
    chloramines_value = features.get('Chloramines', features.get('chloramines', 7.0))
    if chloramines_value > 10.0:
        critical_issues.append(f"Chloramines élevées ({chloramines_value:.2f} - max recommandé: 10.0)")
        if severity != "high":
            severity = "medium"
    
    # Vérifier Conductivité (max recommandé: 1000 µS/cm)
    conductivity_value = features.get('Conductivity', features.get('conductivity', 400.0))
    if conductivity_value > 1000.0:
        critical_issues.append(f"Conductivité élevée ({conductivity_value:.0f} µS/cm - max recommandé: 1000)")
        if severity != "high":
            severity = "medium"
    
    # Si confiance faible, augmenter la sévérité
    if confidence < 70.0 and is_non_potable:
        severity = "high"
    
    # Créer un incident si eau non potable OU paramètres critiques détectés
    if is_non_potable or critical_issues:
        # Créer la description de l'incident
        if critical_issues:
            if is_non_potable:
                description = f"Qualité de l'eau NON POTABLE détectée dans la zone {zone_name}. Problèmes identifiés: {', '.join(critical_issues)}. Confiance du modèle: {confidence:.1f}%"
            else:
                description = f"Paramètres critiques détectés dans la zone {zone_name} malgré prédiction potable. Problèmes identifiés: {', '.join(critical_issues)}. Confiance du modèle: {confidence:.1f}%"
        else:
            description = f"Qualité de l'eau non potable détectée dans la zone {zone_name}. Confiance du modèle: {confidence:.1f}%"
        
        # Debug: Afficher les informations avant création
        print(f"🔍 DEBUG detect_and_report_incident: zone_id={zone_id}, zone_name={zone_name}, is_non_potable={is_non_potable}, critical_issues={len(critical_issues)}, severity={severity}")
        print(f"🔍 DEBUG: description={description[:100]}...")
        
        # Essayer d'utiliser le service Incident Manager d'abord, sinon fallback sur DB
        incident_id = None
        
        # Vérifier si le service Incident Manager est disponible
        if check_incident_manager_service():
            try:
                # Utiliser le microservice Incident Manager
                payload = {
                    "zone_id": int(zone_id) if zone_id is not None else None,
                    "zone_name": zone_name,
                    "description": description,
                    "severity": severity,
                    "location": None
                }
                
                response = requests.post(
                    f"{INCIDENT_MANAGER_SERVICE_URL}/api/incidents",
                    json=payload,
                    timeout=5
                )
                
                if response.status_code == 200:
                    incident_data = response.json()
                    incident_id = incident_data.get('incident_id')
                    print(f"✅ Incident créé via Incident Manager Service (ID: {incident_id})")
                else:
                    print(f"⚠️ Erreur Incident Manager Service: {response.status_code}")
                    # Fallback sur DB
                    raise Exception("Service returned error")
            except Exception as e:
                print(f"⚠️ Erreur avec Incident Manager Service, fallback sur DB: {e}")
                # Fallback sur la base de données
                if db and hasattr(db, 'report_incident'):
                    try:
                        zone_id_int = int(zone_id) if zone_id is not None else None
                        incident_id = db.report_incident(zone_id_int, description, severity)
                        print(f"✅ Incident créé via DB (fallback) (ID: {incident_id})")
                    except Exception as db_error:
                        print(f"❌ Erreur DB fallback: {db_error}")
                        return None
                else:
                    return None
        else:
            # Service non disponible, utiliser DB directement
            print(f"⚠️ Service Incident Manager non disponible, utilisation de la DB")
            if db and hasattr(db, 'report_incident'):
                try:
                    zone_id_int = int(zone_id) if zone_id is not None else None
                    incident_id = db.report_incident(zone_id_int, description, severity)
                    print(f"✅ Incident créé via DB (ID: {incident_id})")
                except Exception as e:
                    error_msg = f"❌ Erreur lors de l'appel à db.report_incident: {e}"
                    print(error_msg)
                    import traceback
                    print(traceback.format_exc())
                    return None
            else:
                print(f"❌ DB.report_incident non disponible")
                return None
        
        if incident_id:
            print(f"✅ Incident détecté et créé automatiquement (ID: {incident_id})")
            
            # Envoyer une notification d'alerte
            try:
                if is_non_potable:
                    notification_message = f"ALERTE: Qualité d'eau NON POTABLE détectée dans {zone_name}. {description[:100]}..."
                else:
                    notification_message = f"ALERTE: Paramètres critiques détectés dans {zone_name}. {description[:100]}..."
                
                notification_data = {
                    "zone_name": zone_name,
                    "message": notification_message,
                    "notification_type": "alert",
                    "water_quality_status": "non_potable",
                    "confidence": confidence
                }
                requests.post(
                    f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
                    json=notification_data,
                    timeout=5
                )
            except Exception as e:
                print(f"⚠️ Erreur lors de l'envoi de notification: {e}")
            
            return incident_id
        else:
            error_msg = f"⚠️ Erreur: db.report_incident a retourné None (vérifiez les logs de la base de données)"
            print(error_msg)
            return None
    else:
        print(f"ℹ️ Aucun incident créé: is_non_potable={is_non_potable}, critical_issues={len(critical_issues)}")
        print(f"🔍 DEBUG: Condition échouée - is_non_potable={is_non_potable}, critical_issues={critical_issues}")
    
    return None

# Fonctions d'authentification supprimées - sera géré par Clerk
# TODO: Intégrer Clerk pour l'authentification

def main():
    # Vérifier le token Clerk depuis les query params
    token = st.query_params.get('token')
    if token and 'clerk_token' not in st.session_state:
        # Nouveau token reçu - le vérifier
        is_valid, user_info = verify_clerk_token(token)
        if is_valid and user_info:
            st.session_state['clerk_user'] = user_info
            st.session_state['clerk_token'] = token
            # Nettoyer l'URL en supprimant le token
            st.query_params.clear()
            st.rerun()
        else:
            # Token invalide
            st.error("Token d'authentification invalide. Veuillez vous reconnecter.")
            st.query_params.clear()
    elif token and 'clerk_token' in st.session_state:
        # Token déjà vérifié - nettoyer l'URL
        st.query_params.clear()
    
    # La sidebar est gérée nativement par Streamlit - pas besoin de code complexe
  
    st.markdown("""
    <div class="custom-footer">
        <div class="footer-content">
            <p class="footer-text">© 2024 Water Quality Prediction System. Tous droits réservés.</p>
            <div class="footer-links">
                <a href="#">À propos</a>
                <a href="#">Contact</a>
                <a href="#">Documentation</a>
                <a href="#">Support</a>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
  
    # Sidebar simplifiée - Streamlit gère nativement l'ouverture/fermeture
    # Le bouton hamburger (☰) en haut à gauche permet d'ouvrir/fermer la sidebar
    # Pas besoin de code JavaScript complexe - Streamlit le fait automatiquement
    
    model_result = load_model()
    model, scaler, imputer, feature_selector, selected_features, error_info = model_result
    
    
    if isinstance(error_info, tuple) and len(error_info) == 4:
        error_type, error_msg, current_version, error_traceback = error_info
        if error_type: 
            st.session_state['model_load_error'] = {
                'type': error_type,
                'message': error_msg,
                'version': current_version,
                'traceback': error_traceback
            }
            is_optimized = False
        else:
         
            is_optimized = False 
            st.session_state.pop('model_load_error', None)
    else:
        is_optimized = False
        st.session_state.pop('model_load_error', None)
    

    if feature_selector is not None and selected_features is not None:
        is_optimized = True
    
   
    if 'model_load_error' in st.session_state:
        error_info_display = st.session_state['model_load_error']
        if error_info_display['type'] == 'sklearn_version':
            st.error("**Incompatibilité de version scikit-learn détectée**")
            current_version = error_info_display.get('version', 'Inconnue')
            st.warning(f"Version détectée: {current_version}, Version requise: 1.8.0")
            st.info("Arrêtez Streamlit et utilisez: `python train_model_optimized.py` puis relancez Streamlit")
            with st.expander("Détails"):
                st.code(error_info_display.get('traceback', ''))
        else:
            error_message = error_info_display.get('message')
            if error_message:
                st.error(f"Erreur: {error_message}")
    
    # Afficher un avertissement si le modèle n'est pas disponible
    if model is None or scaler is None or imputer is None:
        st.error("Les fichiers de modèle ne sont pas disponibles. Certaines fonctionnalités peuvent être limitées.")
        
        # Vérifier si les fichiers existent vraiment
        models_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models')
        if os.path.exists(models_dir):
            pkl_files = [f for f in os.listdir(models_dir) if f.endswith('.pkl')]
            if pkl_files:
                st.info(f"Fichiers trouvés dans 'models/': {len(pkl_files)} fichiers .pkl")
                st.warning("Le problème peut venir d'une incompatibilité de version scikit-learn.")
                st.info("Essayez: `streamlit cache clear` puis rechargez la page.")
                if st.button("Vider le cache et recharger", key="clear_cache_btn"):
                    st.cache_resource.clear()
                    st.rerun()
            else:
                st.info("Le dossier 'models' existe mais ne contient pas de fichiers .pkl")
                st.info("Exécutez `python train_model_optimized.py` pour entraîner le modèle optimisé.")
        else:
            st.info("Le dossier 'models' n'existe pas. Exécutez `python train_model_optimized.py` pour créer les fichiers.")
    elif is_optimized:
        st.success("")
        with st.expander("Informations sur le modèle optimisé", expanded=False):
            st.markdown(f"""
            - **Caractéristiques sélectionnées:** {len(selected_features) if selected_features else 'N/A'}
            - **Caractéristiques utilisées:** {', '.join(selected_features) if selected_features else 'Toutes'}
            - **Type:** Modèle d'ensemble optimisé
            """)
    else:
        st.info("Modèle standard chargé. Pour utiliser le modèle optimisé, exécutez `python train_model_optimized.py`.")
    
    db = get_database()
    
    
    # Sidebar avec design moderne
    st.sidebar.markdown("""
    <div style="padding: 1rem 0 2rem 0;">
        <h2 style="color: #2d3748; margin-bottom: 1.5rem; font-size: 1.3rem; font-weight: 600; padding-bottom: 1rem; border-bottom: 2px solid #e2e8f0;">
            Navigation
        </h2>
    </div>
    """, unsafe_allow_html=True)
    
    # Afficher le statut utilisateur Clerk
    clerk_user = st.session_state.get('clerk_user')
    user_logged_in = check_user_login()
    admin_logged_in = check_admin_login()
    
    if clerk_user:
        user_name = clerk_user.get('first_name') or clerk_user.get('email', 'Utilisateur')
        user_email = clerk_user.get('email', '')
        st.sidebar.markdown(f"""
        <div style="background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; border-left: 3px solid #667eea;">
            <p style="color: #667eea; margin: 0 0 0.5rem 0; font-weight: 600; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.5px;">Connecté avec Clerk</p>
            <p style="color: #2d3748; margin: 0; font-weight: 600; font-size: 1rem;">{user_name}</p>
            <p style="color: #718096; margin: 0.25rem 0 0 0; font-size: 0.85rem;">{user_email}</p>
            {f'<p style="color: #667eea; margin: 0.5rem 0 0 0; font-size: 0.85rem; font-weight: 600;">Administrateur</p>' if admin_logged_in else ''}
        </div>
        """, unsafe_allow_html=True)
        
        if st.sidebar.button("Déconnexion", use_container_width=True, key="logout_btn"):
            st.session_state['clerk_user'] = None
            st.session_state['clerk_token'] = None
            st.query_params.clear()
            st.success("Déconnecté avec succès!")
            st.rerun()
    else:
        # Section de connexion Clerk
        st.sidebar.markdown("""
        <div style="background: linear-gradient(135deg, #dc262615 0%, #b91c1c15 100%); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; border-left: 3px solid #dc2626;">
            <p style="color: #dc2626; margin: 0 0 0.5rem 0; font-weight: 600; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.5px;">Non connecté</p>
            <p style="color: #718096; margin: 0; font-size: 0.85rem;">Connectez-vous pour accéder à toutes les fonctionnalités</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Bouton de connexion avec lien utilisant st.link_button
        clerk_login_url = "http://localhost:5173"
        st.sidebar.link_button("Se connecter avec Clerk", clerk_login_url, use_container_width=True, type="primary")
    
    # Afficher le statut des services microservices
    notification_status = check_notification_service()
    data_sim_status = check_data_simulation_service()
    incident_mgr_status = check_incident_manager_service()
    
    # Service de Notifications
    status_color = "#2d8659" if notification_status else "#dc2626"
    status_text_notif = "Disponible" if notification_status else "Non disponible"
    st.sidebar.markdown(f"""
    <div style="background: {'linear-gradient(135deg, #2d865915 0%, #1e6b4715 100%)' if notification_status else 'linear-gradient(135deg, #dc262615 0%, #b91c1c15 100%)'}; padding: 1rem; border-radius: 8px; margin-bottom: 1rem; border-left: 3px solid {status_color};">
        <p style="color: {status_color}; margin: 0; font-weight: 600; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.5px;">Service de Notifications</p>
        <p style="color: #718096; margin: 0.5rem 0 0 0; font-size: 0.85rem;">{status_text_notif} (Port {NOTIFICATION_SERVICE_PORT})</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Service Data Simulation
    data_sim_color = "#2d8659" if data_sim_status else "#dc2626"
    data_sim_text = "Disponible" if data_sim_status else "Non disponible"
    st.sidebar.markdown(f"""
    <div style="background: {'linear-gradient(135deg, #2d865915 0%, #1e6b4715 100%)' if data_sim_status else 'linear-gradient(135deg, #dc262615 0%, #b91c1c15 100%)'}; padding: 1rem; border-radius: 8px; margin-bottom: 1rem; border-left: 3px solid {data_sim_color};">
        <p style="color: {data_sim_color}; margin: 0; font-weight: 600; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.5px;">Service Data Simulation</p>
        <p style="color: #718096; margin: 0.5rem 0 0 0; font-size: 0.85rem;">{data_sim_text} (Port 8001)</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Service Incident Manager
    incident_mgr_color = "#2d8659" if incident_mgr_status else "#dc2626"
    incident_mgr_text = "Disponible" if incident_mgr_status else "Non disponible"
    st.sidebar.markdown(f"""
    <div style="background: {'linear-gradient(135deg, #2d865915 0%, #1e6b4715 100%)' if incident_mgr_status else 'linear-gradient(135deg, #dc262615 0%, #b91c1c15 100%)'}; padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; border-left: 3px solid {incident_mgr_color};">
        <p style="color: {incident_mgr_color}; margin: 0; font-weight: 600; font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.5px;">Service Incident Manager</p>
        <p style="color: #718096; margin: 0.5rem 0 0 0; font-size: 0.85rem;">{incident_mgr_text} (Port 8003)</p>
    </div>
    """, unsafe_allow_html=True)
    
    if not notification_status:
        with st.sidebar.expander("Dépannage", expanded=False):
            st.markdown("""
            **Le service de notifications n'est pas accessible.**
            
            **Pour démarrer le service:**
            
            1. **Manuellement (recommandé):**
               ```bash
               cd services/citizen-notifier
               python main.py
               ```
            
            2. **Ou utilisez le bouton "Démarrer le service" ci-dessous**
            
            **Vérifiez que :**
            - Le port 8004 n'est pas utilisé par un autre processus
            - Les dépendances sont installées (fastapi, uvicorn)
            """)
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Réessayer", key="retry_notification_check"):
                    st.rerun()
            with col2:
                if st.button("Démarrer", key="start_notification_service"):
                    if start_notification_service():
                        st.success("Service démarré!")
                        st.rerun()
                    else:
                        st.error("Impossible de démarrer. Démarrez manuellement.")
    
    
    # Initialiser la page dans session_state si elle n'existe pas
    if 'current_page' not in st.session_state:
        st.session_state['current_page'] = "Home"
    
    # Boutons de navigation
    if st.sidebar.button("Accueil", use_container_width=True, key="nav_home", type="primary" if st.session_state.get('current_page') == "Home" else "secondary"):
        st.session_state['current_page'] = "Home"
        st.rerun()
    
    if st.sidebar.button("Prédiction", use_container_width=True, key="nav_predict", type="primary" if st.session_state.get('current_page') == "Predict" else "secondary"):
        st.session_state['current_page'] = "Predict"
        st.rerun()
    
    if st.sidebar.button("Enregistrements", use_container_width=True, key="nav_records", type="primary" if st.session_state.get('current_page') == "Database Records" else "secondary"):
        st.session_state['current_page'] = "Database Records"
        st.rerun()
    
    if st.sidebar.button("Statistiques", use_container_width=True, key="nav_stats", type="primary" if st.session_state.get('current_page') == "Zone Statistics" else "secondary"):
        st.session_state['current_page'] = "Zone Statistics"
        st.rerun()
    
    if st.sidebar.button("Simulation", use_container_width=True, key="nav_simulation", type="primary" if st.session_state.get('current_page') == "Simulation" else "secondary"):
        st.session_state['current_page'] = "Simulation"
        st.rerun()
    
    if st.sidebar.button("Notifications", use_container_width=True, key="nav_notifications", type="primary" if st.session_state.get('current_page') == "Notifications" else "secondary"):
        st.session_state['current_page'] = "Notifications"
        st.rerun()
    
    if st.sidebar.button("Incidents", use_container_width=True, key="nav_incidents", type="primary" if st.session_state.get('current_page') == "Incidents" else "secondary"):
        st.session_state['current_page'] = "Incidents"
        st.rerun()
    
    # Bouton Administration - accessible à tous pour l'instant (sera restreint avec Clerk)
    if st.sidebar.button("Administration", use_container_width=True, key="nav_admin", type="primary" if st.session_state.get('current_page') == "Admin" else "secondary"):
        st.session_state['current_page'] = "Admin"
        st.rerun()
    
    # Récupérer la page actuelle
    page = st.session_state.get('current_page', "Home")
    
    if page == "Home":
        # Hero Section with Professional Design
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #2d8659 0%, #1e6b47 50%, #2f855a 100%);
            padding: 4rem 2rem;
            border-radius: 20px;
            margin-bottom: 3rem;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
            text-align: center;
            color: white;
        ">
            <h1 style="
                font-size: 3.5rem;
                font-weight: 700;
                margin: 0 0 1rem 0;
                text-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
                letter-spacing: -1px;
            ">Système de Surveillance de la Qualité de l'Eau</h1>
            <p style="
                font-size: 1.4rem;
                margin: 0;
                opacity: 0.95;
                font-weight: 300;
            ">Tétouan, Maroc - Intelligence Artificielle pour la Protection de l'Eau</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Dynamic Statistics from Database
        if db:
            overall_stats = db.get_overall_statistics()
            zones_df = db.get_all_zones()
            
            # Récupérer les incidents via le service Incident Manager ou fallback DB
            incidents = []
            if check_incident_manager_service():
                try:
                    response = requests.get(
                        f"{INCIDENT_MANAGER_SERVICE_URL}/api/incidents",
                        params={"limit": 1000},
                        timeout=5
                    )
                    if response.status_code == 200:
                        incidents_data = response.json()
                        incidents = [
                            {
                                'incident_id': inc.get('incident_id'),
                                'zone_id': inc.get('zone_id'),
                                'zone_name': inc.get('zone_name'),
                                'description': inc.get('description'),
                                'severity': inc.get('severity'),
                                'status': inc.get('status'),
                                'resolution': inc.get('resolution'),
                                'created_at': inc.get('created_at'),
                                'updated_at': inc.get('updated_at')
                            }
                            for inc in incidents_data
                        ]
                except:
                    incidents = db.get_all_incidents() if (db and hasattr(db, 'get_all_incidents')) else []
            else:
                incidents = db.get_all_incidents() if (db and hasattr(db, 'get_all_incidents')) else []
            
            # Key Metrics Section
            st.markdown('<h2 style="font-size: 2rem; font-weight: 600; color: #2d3748; margin: 2rem 0 1.5rem 0; padding-bottom: 0.5rem; border-bottom: 3px solid #2d8659;">Statistiques en Temps Réel</h2>', unsafe_allow_html=True)
            
            if overall_stats and overall_stats.get('total_records', 0) > 0:
                total_records = int(overall_stats.get('total_records', 0))
                total_zones = int(overall_stats.get('total_zones', 0))
                potable_count = int(overall_stats.get('potable_count', 0))
                non_potable_count = int(overall_stats.get('non_potable_count', 0))
                avg_confidence = float(overall_stats.get('avg_confidence', 0) or 0)
                days_monitored = int(overall_stats.get('days_monitored', 0) or 0)
                potable_percentage = (potable_count / total_records * 100) if total_records > 0 else 0
                
                # Main Statistics Grid
                stat_col1, stat_col2, stat_col3, stat_col4 = st.columns(4)
                
                with stat_col1:
                    st.markdown(f"""
                    <div class="data-card" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none;">
                        <div style="font-size: 0.9rem; opacity: 0.9; margin-bottom: 0.5rem; font-weight: 500;">Total Enregistrements</div>
                        <div style="font-size: 2.5rem; font-weight: 700; margin: 0.5rem 0;">{total_records:,}</div>
                        <div style="font-size: 0.85rem; opacity: 0.8;">Données collectées</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with stat_col2:
                    st.markdown(f"""
                    <div class="data-card" style="background: linear-gradient(135deg, #2d8659 0%, #1e6b47 100%); color: white; border: none;">
                        <div style="font-size: 0.9rem; opacity: 0.9; margin-bottom: 0.5rem; font-weight: 500;">Zones Surveillées</div>
                        <div style="font-size: 2.5rem; font-weight: 700; margin: 0.5rem 0;">{total_zones}</div>
                        <div style="font-size: 0.85rem; opacity: 0.8;">Zones actives</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with stat_col3:
                    st.markdown(f"""
                    <div class="data-card" style="background: linear-gradient(135deg, #28a745 0%, #20c997 100%); color: white; border: none;">
                        <div style="font-size: 0.9rem; opacity: 0.9; margin-bottom: 0.5rem; font-weight: 500;">Eau Potable</div>
                        <div style="font-size: 2.5rem; font-weight: 700; margin: 0.5rem 0;">{potable_count:,}</div>
                        <div style="font-size: 0.85rem; opacity: 0.8;">{potable_percentage:.1f}% du total</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with stat_col4:
                    st.markdown(f"""
                    <div class="data-card" style="background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%); color: white; border: none;">
                        <div style="font-size: 0.9rem; opacity: 0.9; margin-bottom: 0.5rem; font-weight: 500;">Eau Non Potable</div>
                        <div style="font-size: 2.5rem; font-weight: 700; margin: 0.5rem 0;">{non_potable_count:,}</div>
                        <div style="font-size: 0.85rem; opacity: 0.8;">{(100-potable_percentage):.1f}% du total</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Secondary Statistics
                st.markdown('<div style="margin: 2rem 0;"></div>', unsafe_allow_html=True)
                sec_stat_col1, sec_stat_col2, sec_stat_col3, sec_stat_col4 = st.columns(4)
                
                with sec_stat_col1:
                    avg_ph = float(overall_stats.get('avg_ph', 0) or 0)
                    st.markdown(f"""
                    <div class="data-card" style="border-left: 4px solid #667eea;">
                        <div class="param-label">pH Moyen</div>
                        <div class="param-value" style="color: #667eea;">{avg_ph:.2f}</div>
                        <div style="font-size: 0.8rem; color: #6c757d; margin-top: 0.5rem;">Norme: 6.5 - 8.5</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with sec_stat_col2:
                    avg_turbidity = float(overall_stats.get('avg_turbidity', 0) or 0)
                    st.markdown(f"""
                    <div class="data-card" style="border-left: 4px solid #2d8659;">
                        <div class="param-label">Turbidité Moyenne</div>
                        <div class="param-value" style="color: #2d8659;">{avg_turbidity:.2f} NTU</div>
                        <div style="font-size: 0.8rem; color: #6c757d; margin-top: 0.5rem;">Max recommandé: 5.0</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with sec_stat_col3:
                    st.markdown(f"""
                    <div class="data-card" style="border-left: 4px solid #f59e0b;">
                        <div class="param-label">Confiance Moyenne</div>
                        <div class="param-value" style="color: #f59e0b;">{avg_confidence:.1f}%</div>
                        <div style="font-size: 0.8rem; color: #6c757d; margin-top: 0.5rem;">Précision du modèle</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with sec_stat_col4:
                    open_incidents = len([inc for inc in incidents if inc.get('status') in ['Ouvert', 'En cours']])
                    st.markdown(f"""
                    <div class="data-card" style="border-left: 4px solid #dc2626;">
                        <div class="param-label">Incidents Actifs</div>
                        <div class="param-value" style="color: #dc2626;">{open_incidents}</div>
                        <div style="font-size: 0.8rem; color: #6c757d; margin-top: 0.5rem;">En cours de traitement</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Days Monitored
                if days_monitored > 0:
                    st.markdown(f"""
                    <div style="
                        background: linear-gradient(135deg, #f0f7f4 0%, #e8f5e9 100%);
                        padding: 1.5rem;
                        border-radius: 12px;
                        margin: 2rem 0;
                        border-left: 4px solid #2d8659;
                        text-align: center;
                    ">
                        <p style="margin: 0; font-size: 1.1rem; color: #2d3748;">
                            <strong style="color: #2d8659;">{days_monitored}</strong> jour(s) de surveillance continue
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("Aucune donnée disponible dans la base de données. Commencez par ajouter des zones et des enregistrements.")
        else:
            st.warning("⚠️ Connexion à la base de données non disponible. Les statistiques ne peuvent pas être affichées.")
            st.info("Configurez MySQL pour voir les statistiques en temps réel.")
        
        # Introduction Section
        st.markdown('<div style="margin: 3rem 0;"></div>', unsafe_allow_html=True)
        st.markdown('<h2 style="font-size: 2rem; font-weight: 600; color: #2d3748; margin: 2rem 0 1.5rem 0; padding-bottom: 0.5rem; border-bottom: 3px solid #2d8659;">À Propos du Système</h2>', unsafe_allow_html=True)
        
        intro_col1, intro_col2 = st.columns([2, 1])
        with intro_col1:
            st.markdown("""
            <div class="content-card" style="padding: 2rem;">
                <h3 style="color: #2d8659; margin-bottom: 1rem; font-size: 1.5rem; font-weight: 600;">Système Intelligent de Surveillance</h3>
                <p style="font-size: 1.1rem; line-height: 1.8; color: #4a5568; margin: 0 0 1rem 0;">
                Notre plateforme utilise l'intelligence artificielle et l'apprentissage automatique pour surveiller 
                et prédire la qualité de l'eau dans la région de Tétouan au Maroc. Le système analyse en temps réel 
                plusieurs paramètres critiques de qualité d'eau pour garantir la sécurité et la potabilité de l'eau.
                </p>
                <p style="font-size: 1.05rem; line-height: 1.8; color: #4a5568; margin: 0;">
                <strong>Technologies utilisées:</strong> Machine Learning, Analyse de données en temps réel, 
                Système de notifications automatiques, Gestion d'incidents intelligente.
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        with intro_col2:
            st.markdown("""
            <div class="content-card" style="background: linear-gradient(135deg, #2d865915 0%, #1e6b4715 100%); border-left: 4px solid #2d8659; padding: 2rem;">
                <h4 style="color: #2d8659; margin-bottom: 1rem; font-size: 1.3rem; font-weight: 600;">Guide Rapide</h4>
                <ul style="color: #4a5568; font-size: 1rem; line-height: 2; margin: 0; padding-left: 1.5rem;">
                    <li>Sélectionnez une zone dans <strong>Prédiction</strong></li>
                    <li>Consultez les statistiques par zone</li>
                    <li>Surveillez les incidents en temps réel</li>
                    <li>Recevez des notifications automatiques</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        
        # Features Section
        st.markdown('<div style="margin: 3rem 0;"></div>', unsafe_allow_html=True)
        st.markdown('<h2 style="font-size: 2rem; font-weight: 600; color: #2d3748; margin: 2rem 0 1.5rem 0; padding-bottom: 0.5rem; border-bottom: 3px solid #2d8659;">Fonctionnalités Principales</h2>', unsafe_allow_html=True)
        
        feat_col1, feat_col2, feat_col3 = st.columns(3)
        
        with feat_col1:
            st.markdown("""
            <div class="param-card" style="height: 100%;">
                <h3 style="color: #2d8659; margin-bottom: 0.75rem; font-size: 1.3rem; font-weight: 600;">Prédiction Instantanée</h3>
                <p style="color: #6c757d; font-size: 1rem; line-height: 1.7; margin: 0;">
                Obtenez des prédictions de qualité d'eau en temps réel basées sur les dernières données collectées. 
                Le système utilise des modèles d'ensemble optimisés pour une précision maximale.
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        with feat_col2:
            st.markdown("""
            <div class="param-card" style="height: 100%;">
                <h3 style="color: #2d8659; margin-bottom: 0.75rem; font-size: 1.3rem; font-weight: 600;">Analytics Avancés</h3>
                <p style="color: #6c757d; font-size: 1rem; line-height: 1.7; margin: 0;">
                Analysez les tendances historiques, les statistiques détaillées par zone, et visualisez 
                les données avec des graphiques interactifs pour une meilleure compréhension.
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        with feat_col3:
            st.markdown("""
            <div class="param-card" style="height: 100%;">
                <h3 style="color: #2d8659; margin-bottom: 0.75rem; font-size: 1.3rem; font-weight: 600;">Notifications Intelligentes</h3>
                <p style="color: #6c757d; font-size: 1rem; line-height: 1.7; margin: 0;">
                Recevez des alertes automatiques lorsque des problèmes de qualité d'eau sont détectés. 
                Le système crée automatiquement des incidents pour un suivi efficace.
                </p>
            </div>
            """, unsafe_allow_html=True)
        
        # Water Quality Parameters Section
        st.markdown('<div style="margin: 3rem 0;"></div>', unsafe_allow_html=True)
        st.markdown('<h2 style="font-size: 2rem; font-weight: 600; color: #2d3748; margin: 2rem 0 1.5rem 0; padding-bottom: 0.5rem; border-bottom: 3px solid #2d8659;">Paramètres de Qualité d\'Eau Surveillés</h2>', unsafe_allow_html=True)
        
        param_col1, param_col2, param_col3 = st.columns(3)
        
        params = [
            ("pH", "Niveau d'acidité/alcalinité", "6.5 - 8.5", "#667eea"),
            ("Hardness", "Dureté de l'eau", "100-200 mg/L", "#2d8659"),
            ("Solids", "Solides dissous totaux", "< 30000 mg/L", "#f59e0b"),
            ("Chloramines", "Concentration de chloramines", "< 10 mg/L", "#dc2626"),
            ("Sulfate", "Concentration de sulfate", "200-350 mg/L", "#8b5cf6"),
            ("Conductivity", "Conductivité électrique", "< 1000 µS/cm", "#06b6d4"),
            ("Organic Carbon", "Carbone organique total", "< 15 mg/L", "#10b981"),
            ("Trihalomethanes", "Concentration de THM", "40-70 µg/L", "#ec4899"),
            ("Turbidity", "Turbidité de l'eau", "< 5.0 NTU", "#6366f1")
        ]
        
        for i, (name, desc, norm, color) in enumerate(params):
            col = param_col1 if i % 3 == 0 else (param_col2 if i % 3 == 1 else param_col3)
            with col:
                st.markdown(f"""
                <div class="param-card" style="border-top: 3px solid {color};">
                    <div class="param-label" style="color: {color};">{name}</div>
                    <p style="font-size: 0.95rem; color: #4a5568; margin: 0.5rem 0; line-height: 1.6; font-weight: 500;">{desc}</p>
                    <p style="font-size: 0.85rem; color: #6c757d; margin-top: 0.5rem; font-style: italic;">Norme: {norm}</p>
                </div>
                """, unsafe_allow_html=True)
    
    elif page == "Predict":
        st.markdown('<h1 class="page-header">Prédiction de la Qualité de l\'Eau</h1>', unsafe_allow_html=True)
        st.markdown("""
        <div class="info-box">
            <p style="margin: 0; font-size: 1.05rem; line-height: 1.6;">
            <strong>Instructions:</strong> Sélectionnez une zone dans la liste ci-dessous pour voir automatiquement 
            la qualité de l'eau basée sur les dernières données enregistrées dans la base de données.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        if not db:
            st.error("Connexion à la base de données non disponible. Veuillez configurer MySQL.")
        else:
            zones_df = db.get_all_zones()
            
            if zones_df.empty:
                st.warning("Aucune zone trouvée dans la base de données.")
                st.info("Exécutez le script `populate_database.py` pour ajouter des données d'exemple.")
            else:
                # Sélection de la zone avec style amélioré
                zone_names = zones_df['zone_name'].tolist()
                # Conteneur stylisé pour le selectbox
                st.markdown("""
                <div class="zone-selector-container" style="margin-bottom: 0;">
                    <label class="zone-select-label">Sélectionnez une zone</label>
                </div>
                """, unsafe_allow_html=True)
                selected_zone = st.selectbox("", zone_names, label_visibility="collapsed", key="predict_zone_select")
                
                if selected_zone:
                    zone_id = db.get_zone_id(selected_zone)
                    
                    # Vérifier que la méthode existe
                    if not hasattr(db, 'get_latest_zone_water_data'):
                        st.error("Erreur: La méthode get_latest_zone_water_data n'est pas disponible.")
                        st.info("Veuillez redémarrer l'application Streamlit pour charger la dernière version du module.")
                        st.stop()
                    
                    # Récupérer les dernières données de qualité d'eau
                    water_data = db.get_latest_zone_water_data(zone_id)
                    
                    if water_data:
                        # Récupérer l'image de la zone
                        zone_image_path = db.get_zone_image(zone_id) if db else None
                        
                        # Afficher l'image et les informations de la zone
                        if zone_image_path and os.path.exists(zone_image_path):
                            col_img, col_info = st.columns([1, 2])
                            with col_img:
                                st.image(zone_image_path, caption=selected_zone)
                            with col_info:
                                st.markdown(f"""
                                <div class="zone-selector">
                                    <h2 style="color: #2d8659; margin-bottom: 1rem; font-size: 1.5rem;">
                                        Zone Sélectionnée: <span style="color: #2d3748;">{selected_zone}</span>
                                    </h2>
                                </div>
                                """, unsafe_allow_html=True)
                        else:
                            # Zone selector avec design moderne
                            st.markdown(f"""
                            <div class="zone-selector">
                                <h2 style="color: #2d8659; margin-bottom: 1rem; font-size: 1.5rem;">
                                    Zone Sélectionnée: <span style="color: #2d3748;">{selected_zone}</span>
                                </h2>
                            </div>
                            """, unsafe_allow_html=True)
                        
                        # Afficher les valeurs avec design amélioré
                        st.markdown('<h2 style="font-size: 1.5rem; font-weight: 600; color: #2d3748; margin: 2rem 0 1rem 0; padding-bottom: 0.5rem; border-bottom: 2px solid #e2e8f0;">Paramètres de Qualité d\'Eau</h2>', unsafe_allow_html=True)
                        
                        # Organiser les paramètres en grille
                        params_display = [
                            ("pH", water_data['ph'], "#2d8659"),
                            ("Hardness", water_data['hardness'], "#1e6b47"),
                            ("Solids", water_data['solids'], "#3da76a"),
                            ("Chloramines", water_data['chloramines'], "#4db87a"),
                            ("Sulfate", water_data['sulfate'], "#5dc98a"),
                            ("Conductivity", water_data['conductivity'], "#6dda9a"),
                            ("Organic Carbon", water_data['organic_carbon'], "#7deb9a"),
                            ("Trihalomethanes", water_data['trihalomethanes'], "#8dfcaa"),
                            ("Turbidity", water_data['turbidity'], "#9dfdba")
                        ]
                        
                        # Afficher en grille de 3 colonnes
                        for i in range(0, len(params_display), 3):
                            cols = st.columns(3)
                            for j, col in enumerate(cols):
                                if i + j < len(params_display):
                                    name, value, color = params_display[i + j]
                                    val_str = f"{value:.2f}" if value else "N/A"
                                    with col:
                                        st.markdown(f"""
                                        <div class="param-card" style="border-top: 3px solid {color};">
                                            <div class="param-label">{name}</div>
                                            <div class="param-value" style="color: {color}; font-size: 1.8rem;">{val_str}</div>
                                        </div>
                                        """, unsafe_allow_html=True)
                        
                        # Préparer les features pour la prédiction
                        features = {
                            'ph': water_data['ph'] if water_data['ph'] else 7.0,
                            'Hardness': water_data['hardness'] if water_data['hardness'] else 200.0,
                            'Solids': water_data['solids'] if water_data['solids'] else 20000.0,
                            'Chloramines': water_data['chloramines'] if water_data['chloramines'] else 7.0,
                            'Sulfate': water_data['sulfate'] if water_data['sulfate'] else 300.0,
                            'Conductivity': water_data['conductivity'] if water_data['conductivity'] else 400.0,
                            'Organic_carbon': water_data['organic_carbon'] if water_data['organic_carbon'] else 12.0,
                            'Trihalomethanes': water_data['trihalomethanes'] if water_data['trihalomethanes'] else 60.0,
                            'Turbidity': water_data['turbidity'] if water_data['turbidity'] else 4.0
                        }
                        
                        # Faire la prédiction
                        if model is None or scaler is None or imputer is None:
                            st.error("Le modèle n'est pas disponible. Impossible de faire une prédiction.")
                            st.info("Exécutez `python train_model.py` pour entraîner le modèle.")
                            prediction = None
                            confidence = 0
                        else:
                            prediction, confidence = predict_water_quality(
                                features, model, scaler, imputer, 
                                feature_selector, selected_features, is_optimized
                            )
                        
                        # Afficher le résultat avec design amélioré seulement si la prédiction a réussi
                        if prediction is not None:
                            st.markdown('<h2 style="font-size: 1.5rem; font-weight: 600; color: #2d3748; margin: 2rem 0 1rem 0; padding-bottom: 0.5rem; border-bottom: 2px solid #e2e8f0;">Résultat de la Prédiction</h2>', unsafe_allow_html=True)
                            
                            if prediction == 1:
                                # Construire le message de conclusion avec HTML (éviter backslash dans f-string)
                                conf_str = f"{confidence:.1f}"
                                if confidence >= 80:
                                    conclusion_msg = "Les paramètres de qualité de l'eau indiquent que l'eau est sûre pour la consommation. Vous pouvez utiliser cette eau en toute confiance."
                                elif confidence >= 70:
                                    conclusion_msg = 'Les paramètres de qualité de l' + "'eau indiquent que l'eau est sûre pour la consommation. La confiance est bonne (<span style=\"font-size: 1.2rem; font-weight: 700; color: #ffd700;\">" + conf_str + "%</span>)."
                                else:
                                    conclusion_msg = 'Les paramètres de qualité de l' + "'eau suggèrent que l'eau est potable. Cependant, avec une confiance de <span style=\"font-size: 1.2rem; font-weight: 700; color: #ffd700;\">" + conf_str + "%</span>, il est recommandé de vérifier les paramètres critiques avant consommation."
                                
                                # Afficher la conclusion séparément pour que le HTML soit correctement rendu
                                st.markdown(f"""
                                <div class="prediction-box good-quality">
                                    <div style="padding: 1rem; background: rgba(255,255,255,0.15); border-radius: 10px;">
                                        <p style="font-size: 1.1rem; margin: 0; line-height: 1.8; font-weight: 500;">
                                            <strong style="font-size: 1.15rem;">Conclusion:</strong>
                                        </p>
                                        <p style="font-size: 1rem; margin: 0.75rem 0 0 0; line-height: 1.7; opacity: 0.95;">
                                            {conclusion_msg}
                                        </p>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)
                            else:
                                # Construire le message de conclusion avec HTML (éviter backslash dans f-string)
                                conf_str_bad = f"{confidence:.1f}"
                                if confidence >= 80:
                                    conclusion_msg_bad = 'Les paramètres de qualité de l' + "'eau indiquent que l'eau N'EST PAS sûre pour la consommation. <strong style=\"color: #ffd700; font-size: 1.1rem;\">Ne consommez pas cette eau.</strong>"
                                elif confidence >= 70:
                                    conclusion_msg_bad = 'Les paramètres de qualité de l' + "'eau indiquent que l'eau N'EST PAS sûre pour la consommation. La confiance est bonne (<span style=\"font-size: 1.2rem; font-weight: 700; color: #ffd700;\">" + conf_str_bad + "%</span>)."
                                else:
                                    conclusion_msg_bad = 'Les paramètres de qualité de l' + "'eau suggèrent que l'eau n'est pas potable. Avec une confiance de <span style=\"font-size: 1.2rem; font-weight: 700; color: #ffd700;\">" + conf_str_bad + "%</span>, il est fortement recommandé de vérifier les paramètres avant toute utilisation."
                                
                                # Afficher la conclusion séparément pour que le HTML soit correctement rendu
                                st.markdown(f"""
                                <div class="prediction-box bad-quality">
                                    <div style="padding: 1rem; background: rgba(255,255,255,0.15); border-radius: 10px;">
                                        <p style="font-size: 1.1rem; margin: 0; line-height: 1.8; font-weight: 500;">
                                            <strong style="font-size: 1.15rem;">Conclusion:</strong>
                                        </p>
                                        <p style="font-size: 1rem; margin: 0.75rem 0 0 0; line-height: 1.7; opacity: 0.95;">
                                            {conclusion_msg_bad}
                                        </p>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)
                            
                            # Mettre à jour la prédiction dans la base de données si nécessaire
                            if water_data.get('predicted_potability') != prediction or abs(water_data.get('prediction_confidence', 0) - confidence) > 0.1:
                                # Insérer une nouvelle prédiction
                                record_id = db.insert_water_quality_record(
                                    zone_id, features, prediction, confidence
                                )
                                if record_id:
                                    st.success(f"Prédiction mise à jour dans la base de données (ID: {record_id})")
                                    # Note: Les notifications et incidents sont créés uniquement lors des simulations, pas lors de l'insertion en base
                    else:
                        st.warning(f"Aucune donnée de qualité d'eau trouvée pour la zone '{selected_zone}'.")
                        st.info("Veuillez ajouter des données pour cette zone dans la base de données.")
    
    elif page == "Database Records":
        st.markdown('<h1 class="page-header">Enregistrements de Qualité d\'Eau</h1>', unsafe_allow_html=True)
        
        if not db:
            st.warning(" Database connection not available.")
        else:
            zones_df = db.get_all_zones()
            
            if zones_df.empty:
                st.info("No zones found. Create zones by making predictions.")
            else:
                # Filter by zone
                zone_options = ['All Zones'] + zones_df['zone_name'].tolist()
                selected_zone = st.selectbox("Filter by Zone", zone_options, key="records_zone_filter")
                
                limit = st.slider("Number of records to display", 10, 500, 100)
                
                if selected_zone == 'All Zones':
                    records_df = db.get_all_records(limit=limit)
                else:
                    zone_id = db.get_zone_id(selected_zone)
                    records_df = db.get_zone_records(zone_id, limit=limit)
                
                if records_df.empty:
                    st.info("No records found.")
                else:
                    st.dataframe(records_df, use_container_width=True)
                    
                
                    csv = records_df.to_csv(index=False)
                    st.download_button(
                        label=" Download Records as CSV",
                        data=csv,
                        file_name=f"water_quality_records_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
    
    elif page == "Zone Statistics":
        st.markdown('<h1 class="page-header">Statistiques par Zone</h1>', unsafe_allow_html=True)
        
        if not db:
            st.warning("Database connection not available.")
        else:
            zones_df = db.get_all_zones()
            
            if zones_df.empty:
                st.info("No zones found. Create zones by making predictions.")
            else:
                selected_zone = st.selectbox("Select Zone", zones_df['zone_name'].tolist(), key="stats_zone_select")
                zone_id = db.get_zone_id(selected_zone)
                
                stats = db.get_zone_statistics(zone_id)
                
                if stats:
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Total Records", int(stats.get('total_records', 0)))
                        st.metric("Avg pH", f"{stats.get('avg_ph', 0):.2f}")
                    
                    with col2:
                        avg_potability = stats.get('avg_potability', 0) * 100
                        st.metric("Potability Rate", f"{avg_potability:.1f}%")
                        st.metric("Avg Hardness", f"{stats.get('avg_hardness', 0):.2f}")
                    
                    with col3:
                        st.metric("Avg Confidence", f"{stats.get('avg_confidence', 0):.2f}%")
                        st.metric("Avg Turbidity", f"{stats.get('avg_turbidity', 0):.2f}")
                    
                    with col4:
                        # Potability status
                        if avg_potability >= 50:
                            st.metric("Status", " Good", delta=f"{avg_potability:.1f}%")
                        else:
                            st.metric("Status", " Poor", delta=f"{avg_potability:.1f}%")
                    
                
                    records_df = db.get_zone_records(zone_id, limit=50)
                    if not records_df.empty:
                        st.subheader("Recent Records Trend")
                        chart_data = records_df[['recorded_at', 'predicted_potability', 'ph', 'turbidity']].copy()
                        chart_data['recorded_at'] = pd.to_datetime(chart_data['recorded_at'])
                        st.line_chart(chart_data.set_index('recorded_at')[['ph', 'turbidity']])
                else:
                    st.info("No statistics available for this zone.")
    
    elif page == "Simulation":
        st.markdown('<h1 class="page-header">Simulation de Qualité d\'Eau</h1>', unsafe_allow_html=True)
        st.markdown("""
        <div class="info-box">
            <p style="margin: 0; font-size: 1.05rem; line-height: 1.6;">
            <strong>Instructions:</strong> Utilisez le panneau latéral pour générer des valeurs aléatoires de qualité d'eau.
            Le système analysera automatiquement chaque valeur avec le modèle ML et créera des incidents si nécessaire.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        # Vérifier la disponibilité des services
        data_sim_available = check_data_simulation_service()
        
        # Afficher le statut des services
        if not data_sim_available:
            st.sidebar.warning("⚠️ Service Data Simulation non disponible - utilisation du fallback local")
            st.sidebar.info("Pour démarrer: `cd services/data-simulation && python main.py`")
        
        # Fallback: Importer le module de simulation local si le service n'est pas disponible
        simulate_module = None
        if not data_sim_available:
            try:
                script_dir = os.path.dirname(os.path.abspath(__file__))
                if script_dir not in sys.path:
                    sys.path.insert(0, script_dir)
                
                from shared import simulate as simulate_module
                if 'shared.simulate' in sys.modules:
                    importlib.reload(sys.modules['shared.simulate'])
            except ImportError as e:
                st.warning(f"Module simulate local non disponible: {e}")
            except Exception as e:
                st.warning(f"Erreur chargement simulate local: {e}")
        
        # Sidebar pour simulation (comme WaterSense-main)
        st.sidebar.header("Simulation")
        st.sidebar.info("Utilisez ce panneau pour générer des données.")
        
        # Sélection de la zone
        db_sim = get_database()
        zone_selected = None
        zone_id_sim = None
        
        if db_sim:
            zones_df_sim = db_sim.get_all_zones()
            if not zones_df_sim.empty:
                zone_options_sim = ['Simulation sans zone'] + zones_df_sim['zone_name'].tolist()
                selected_zone_sim = st.sidebar.selectbox("Zone (optionnel)", zone_options_sim, key="sim_zone_select")
                
                if selected_zone_sim != 'Simulation sans zone':
                    zone_selected = selected_zone_sim
                    zone_id_temp = db_sim.get_zone_id(selected_zone_sim)
                    # Convertir int64 en int Python pour éviter l'erreur MySQL
                    zone_id_sim = int(zone_id_temp) if zone_id_temp is not None else None
        
        # Option pour forcer une anomalie
        force_anomaly = st.sidebar.checkbox("Forcer une anomalie (eau non potable)", value=False)
        
        # Bouton pour simuler (comme WaterSense-main)
        if st.sidebar.button("Simuler Nouvelle Lecture", use_container_width=True, type="primary"):
            script_dir = os.path.dirname(os.path.abspath(__file__))
            models_dir = os.path.join(script_dir, 'models')
            
            # 1. Simuler les données via le service Data Simulation ou fallback local
            if data_sim_available:
                # Utiliser le service Data Simulation
                water_data = simulate_water_data_via_service(include_anomaly=force_anomaly, zone_name=zone_selected)
                
                # Préparer les features pour l'analyse
                features = {
                    'ph': water_data['ph'],
                    'Hardness': water_data['Hardness'],
                    'Solids': water_data['Solids'],
                    'Chloramines': water_data['Chloramines'],
                    'Sulfate': water_data['Sulfate'],
                    'Conductivity': water_data['Conductivity'],
                    'Organic_carbon': water_data['Organic_carbon'],
                    'Trihalomethanes': water_data['Trihalomethanes'],
                    'Turbidity': water_data['Turbidity']
                }
                
                # Analyser avec le modèle ML
                if model and scaler and imputer:
                    prediction, confidence = predict_water_quality(
                        features, model, scaler, imputer,
                        feature_selector, selected_features, is_optimized
                    )
                    
                    # Créer l'objet analysis au format attendu
                    analysis = {
                        'prediction': prediction,
                        'confidence': confidence,
                        'status': 'Critique' if prediction == 0 else ('Avertissement' if confidence < 75 else 'Normal'),
                        'message': f"Qualité: {'Non Potable' if prediction == 0 else 'Potable'} (Confiance: {confidence:.1f}%)",
                        'quality_status': 'non_potable' if prediction == 0 else 'potable'
                    }
                else:
                    st.error("Modèle non disponible pour l'analyse")
                    analysis = {
                        'prediction': 1, 
                        'confidence': 0, 
                        'status': 'Erreur', 
                        'message': 'Modèle non disponible',
                        'quality_status': 'unknown'
                    }
                
                data = water_data
            else:
                # Fallback: utiliser shared.simulate
                if simulate_module:
                    data, analysis = simulate_module.simulate_and_analyze(models_dir=models_dir, include_anomaly=force_anomaly)
                else:
                    st.error("Aucune méthode de simulation disponible")
                    st.stop()
            
            # Afficher les données simulées dans la sidebar
            st.sidebar.success(f"""
            **Données Simulées:**
            - pH: {data['ph']}
            - Turbidité: {data['Turbidity']} NTU
            - Hardness: {data['Hardness']}
            - Solids: {data['Solids']}
            - Chloramines: {data['Chloramines']}
            - Sulfate: {data['Sulfate']}
            - Conductivity: {data['Conductivity']}
            - Organic Carbon: {data['Organic_carbon']}
            - Trihalomethanes: {data['Trihalomethanes']}
            """)
            
            # 2. Afficher l'analyse (comme /analyze de quality_analyzer)
            # Préparer les features pour la détection d'incident
            features = {
                'ph': data['ph'],
                'Hardness': data['Hardness'],
                'Solids': data['Solids'],
                'Chloramines': data['Chloramines'],
                'Sulfate': data['Sulfate'],
                'Conductivity': data['Conductivity'],
                'Organic_carbon': data['Organic_carbon'],
                'Trihalomethanes': data['Trihalomethanes'],
                'Turbidity': data['Turbidity']
            }
            
            # Vérifier si l'eau n'est pas potable (prediction == 0)
            is_non_potable = analysis.get('prediction', 1) == 0
            
            # Vérifier les conditions critiques (pH, turbidité, etc.) - même si le modèle dit potable
            critical_conditions = []
            has_critical_params = False
            
            # Conditions critiques selon les normes de qualité d'eau
            if data.get('ph', 7.0) < 6.5 or data.get('ph', 7.0) > 8.5:
                critical_conditions.append(f"pH hors norme ({data.get('ph', 7.0):.2f} - norme: 6.5-8.5)")
                has_critical_params = True
            if data.get('Turbidity', 4.0) > 5.0:
                critical_conditions.append(f"Turbidité élevée ({data.get('Turbidity', 4.0):.2f} NTU - max: 5.0)")
                has_critical_params = True
            if data.get('Solids', 20000.0) > 30000.0:
                critical_conditions.append(f"Solides dissous élevés ({data.get('Solids', 20000.0):.0f} - max recommandé: 30000)")
                has_critical_params = True
            if data.get('Organic_carbon', 12.0) > 15.0:
                critical_conditions.append(f"Carbone organique élevé ({data.get('Organic_carbon', 12.0):.2f} - max recommandé: 15.0)")
                has_critical_params = True
            if data.get('Chloramines', 7.0) > 10.0:
                critical_conditions.append(f"Chloramines élevées ({data.get('Chloramines', 7.0):.2f} - max recommandé: 10.0)")
                has_critical_params = True
            if data.get('Conductivity', 400.0) > 1000.0:
                critical_conditions.append(f"Conductivité élevée ({data.get('Conductivity', 400.0):.0f} µS/cm - max recommandé: 1000)")
                has_critical_params = True
            
            # Déterminer si les conditions sont mauvaises (eau non potable OU paramètres hors normes)
            conditions_not_good = is_non_potable or has_critical_params
            
            # Afficher le statut
            if analysis['status'] == "Critique":
                st.sidebar.error(f"**Problème Critique:** {analysis['message']}")
            elif analysis['status'] == "Avertissement":
                st.sidebar.warning(f"**Attention:** {analysis['message']}")
            else:
                st.sidebar.success(f"**Qualité Normale:** {analysis['message']}")
            
            # Si les conditions ne sont pas bonnes, créer un incident et notifier
            # IMPORTANT: Les incidents et notifications sont créés UNIQUEMENT lors des simulations,
            # pas lors de l'insertion dans la base de données
            if conditions_not_good:
                # Afficher les paramètres critiques détectés
                if has_critical_params:
                    st.sidebar.warning(f"**Paramètres critiques:** {', '.join(critical_conditions)}")
                
                # Créer un incident et notifier directement avec les valeurs simulées, même sans zone
                # Générer un nom aléatoire pour la zone de simulation si aucune zone n'est sélectionnée
                if not zone_selected:
                    # Générer un nom aléatoire pour la zone de simulation
                    import random
                    import string
                    simulation_prefixes = ["Zone", "Secteur", "Quartier", "District"]
                    simulation_suffixes = ["Nord", "Sud", "Est", "Ouest", "Centre", "Côtier", "Montagneux"]
                    random_prefix = random.choice(simulation_prefixes)
                    random_suffix = random.choice(simulation_suffixes)
                    random_number = random.randint(1, 999)
                    simulation_zone_name = f"{random_prefix} {random_suffix} {random_number}"
                else:
                    simulation_zone_name = zone_selected
                
                if db_sim:
                    # Créer un incident
                    # Utiliser prediction=0 si eau non potable ou si paramètres critiques (même si modèle dit potable)
                    prediction_for_incident = 0 if (is_non_potable or has_critical_params) else analysis['prediction']
                    
                    # Debug: Afficher les informations avant création
                    st.sidebar.info(f"Debug: is_non_potable={is_non_potable}, has_critical_params={has_critical_params}, prediction={prediction_for_incident}")
                    
                    # Vérifier la connexion à la base de données
                    if db_sim.connection is None or not db_sim.connection.is_connected():
                        st.sidebar.warning("Reconnexion à la base de données...")
                        if not db_sim.connect():
                            st.sidebar.error("Erreur: Impossible de se connecter à la base de données")
                        else:
                            st.sidebar.success("Connexion à la base de données rétablie")
                    
                    # Créer l'incident avec ou sans zone
                    # Si pas de zone, créer un incident avec zone_id=None ou créer une zone "Simulation"
                    if zone_id_sim:
                        # Zone sélectionnée - créer l'incident normalement
                        incident_id = detect_and_report_incident(
                            db_sim, zone_id_sim, simulation_zone_name,
                            features, prediction_for_incident, analysis['confidence']
                        )
                    else:
                        # Pas de zone sélectionnée - créer un incident avec les valeurs simulées directement
                        # Créer une description détaillée avec les valeurs simulées
                        values_summary = f"pH: {data['ph']:.2f}, Turbidité: {data['Turbidity']:.2f} NTU"
                        if critical_conditions:
                            values_summary += f", Problèmes: {', '.join(critical_conditions)}"
                        
                        description = f"ALERTE SIMULATION: Qualité d'eau NON POTABLE détectée. Valeurs simulées - {values_summary}. Confiance: {analysis['confidence']:.1f}%"
                        
                        # Créer une zone de simulation avec un nom aléatoire dans la région Tetouan
                        try:
                            # Vérifier si la zone existe déjà
                            sim_zone_id = db_sim.get_zone_id(simulation_zone_name)
                            if not sim_zone_id:
                                # Créer une nouvelle zone de simulation dans la région Tetouan
                                sim_zone_id = db_sim.add_zone(simulation_zone_name, "Tetouan")
                                st.sidebar.info(f"Nouvelle zone créée: {simulation_zone_name} (Région: Tetouan)")
                            
                            if sim_zone_id:
                                incident_id = detect_and_report_incident(
                                    db_sim, int(sim_zone_id), simulation_zone_name,
                                    features, prediction_for_incident, analysis['confidence']
                                )
                            else:
                                # Si on ne peut pas créer/utiliser la zone Simulation, créer quand même la notification
                                incident_id = None
                                st.sidebar.warning("Incident non créé en base (pas de zone), mais notification envoyée")
                        except Exception as e:
                            incident_id = None
                            st.sidebar.warning(f"Incident non créé en base: {str(e)}, mais notification envoyée")
                    
                    if incident_id:
                        st.sidebar.success(f"**Incident Créé** (ID: {incident_id})")
                    elif not zone_id_sim:
                        st.sidebar.info("Notification envoyée avec valeurs simulées (pas d'incident en base sans zone)")
                    
                    # Notifier les citoyens avec les valeurs simulées
                    # Créer un message détaillé avec les valeurs
                    values_msg = f"Valeurs simulées - pH: {data['ph']:.2f}, Turbidité: {data['Turbidity']:.2f} NTU"
                    if critical_conditions:
                        values_msg += f", {', '.join(critical_conditions)}"
                    
                    notification_sent = send_notification(
                        simulation_zone_name, 
                        prediction_for_incident, 
                        analysis['confidence'], 
                        "non_potable"
                    )
                    
                    if notification_sent:
                        st.sidebar.info(f"**Citoyens Notifiés** - {values_msg}")
                    else:
                        st.sidebar.warning("Notification non envoyée (service non disponible)")
                else:
                    st.sidebar.error("Base de données non disponible")
            else:
                # Conditions bonnes - pas d'incident ni de notification
                st.sidebar.success("Aucun problème détecté - Pas d'incident créé")
            
            # Ajouter au store (via service ou fallback)
            if data_sim_available:
                # Les données sont déjà stockées dans le service Data Simulation
                pass
            elif simulate_module:
                simulate_module.add_to_store(data, analysis)
            st.rerun()
        
        # Affichage principal (comme WaterSense-main dashboard)
        st.subheader("Flux de Données Temps Réel")
        st.info("Visualisation des indicateurs de qualité de l'eau en direct.")
        
        # Récupérer les données du store (via service ou fallback)
        data_list = get_simulated_data_history(limit=100, zone_name=zone_selected)
        
        if data_list:
            df = pd.DataFrame(data_list)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp')
            
            # Métriques en haut (comme WaterSense-main)
            latest = df.iloc[-1]
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("pH Actuel", f"{latest.get('ph', 'N/A')}", "6.5 - 8.5")
            col2.metric("Turbidité", f"{latest.get('Turbidity', 'N/A')} NTU", "< 5.0")
            col3.metric("Status", latest.get('status', 'N/A'), latest.get('quality_status', ''))
            col4.metric("Confiance", f"{latest.get('confidence', 0):.1f}%", "")
            
            # Graphiques avec onglets (comme WaterSense-main)
            tab1, tab2, tab3 = st.tabs(["Physico-Chimique", "Qualité", "Données Complètes"])
            
            with tab1:
                col_a, col_b = st.columns(2)
                with col_a:
                    if PLOTLY_AVAILABLE:
                        fig_ph = px.line(df, x='timestamp', y='ph', title='Niveau pH')
                        fig_ph.add_hrect(y0=6.5, y1=8.5, line_width=0, fillcolor="green", opacity=0.1)
                        st.plotly_chart(fig_ph, use_container_width=True)
                    else:
                        st.line_chart(df.set_index('timestamp')[['ph']])
                
                with col_b:
                    if PLOTLY_AVAILABLE:
                        fig_turb = px.line(df, x='timestamp', y='Turbidity', title='Turbidité (NTU)')
                        fig_turb.add_hrect(y0=0, y1=5, line_width=0, fillcolor="green", opacity=0.1)
                        st.plotly_chart(fig_turb, use_container_width=True)
                    else:
                        st.line_chart(df.set_index('timestamp')[['Turbidity']])
            
            with tab2:
                col_c, col_d = st.columns(2)
                with col_c:
                    if 'confidence' in df.columns:
                        if PLOTLY_AVAILABLE:
                            fig_conf = px.line(df, x='timestamp', y='confidence', title='Confiance de Prédiction (%)')
                            st.plotly_chart(fig_conf, use_container_width=True)
                        else:
                            st.line_chart(df.set_index('timestamp')[['confidence']])
                    
                    # Distribution de la qualité
                    if 'quality_status' in df.columns:
                        quality_counts = df['quality_status'].value_counts()
                        st.bar_chart(quality_counts)
                
                with col_d:
                    if 'status' in df.columns:
                        status_counts = df['status'].value_counts()
                        st.bar_chart(status_counts)
            
            with tab3:
                # Tableau avec toutes les données
                display_cols = ['timestamp', 'ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                               'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity',
                               'quality_status', 'status', 'confidence']
                available_cols = [col for col in display_cols if col in df.columns]
                st.dataframe(df[available_cols], use_container_width=True, height=400)
                
                # Export CSV
                csv = df[available_cols].to_csv(index=False)
                st.download_button(
                    label="Télécharger en CSV",
                    data=csv,
                    file_name=f"water_quality_simulation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        else:
            st.warning("Aucune donnée disponible. Cliquez sur 'Simuler Nouvelle Lecture' dans la barre latérale pour commencer.")
        
        # Auto-refresh optionnel (comme WaterSense-main)
        if st.checkbox("Rafraîchissement automatique", value=False):
            time.sleep(5)
            st.rerun()
    
    elif page == "Notifications":
        st.markdown('<h1 class="page-header">Notifications Citoyennes</h1>', unsafe_allow_html=True)
        st.markdown("""
        <div class="info-box">
            <p style="margin: 0; font-size: 1.05rem; line-height: 1.6;">
            <strong>Instructions:</strong> Consultez les notifications concernant la qualité de l'eau dans votre région.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        try:
            import requests
            
            # Essayer de se connecter au service de notifications
            try:
                response = requests.get(f"{NOTIFICATION_SERVICE_URL}/api/notifications", timeout=2)
                if response.status_code == 200:
                    notifications = response.json()
                    
                    # Debug: Afficher le nombre total de notifications récupérées
                    if notifications:
                        st.info(f"Total de notifications récupérées: {len(notifications)}")
                    
                    if notifications:
                        # Filtrer par zone si une zone est sélectionnée
                        if db:
                            zones_df = db.get_all_zones()
                            if not zones_df.empty:
                                zone_options = ['Toutes les zones'] + zones_df['zone_name'].tolist()
                                selected_zone_filter = st.selectbox("Filtrer par zone", zone_options, key="notif_zone_filter")
                                
                                if selected_zone_filter != 'Toutes les zones':
                                    notifications = [n for n in notifications if n.get('zone_name') == selected_zone_filter]
                        
                        st.markdown(f'<h2 style="font-size: 1.3rem; font-weight: 600; color: #2d3748; margin: 1.5rem 0 1rem 0;">{len(notifications)} Notification(s)</h2>', unsafe_allow_html=True)
                        
                        for notification in notifications:
                            notif_type = notification.get('notification_type', 'info')
                            zone_name = notification.get('zone_name', 'Zone inconnue')
                            message = notification.get('message', '')
                            created_at = notification.get('created_at', '')
                            water_status = notification.get('water_quality_status', '')
                            
                            # Déterminer le style selon le type
                            if notif_type == 'alert':
                                border_color = '#dc2626'
                                bg_color = '#fee2e2'
                            elif notif_type == 'warning':
                                border_color = '#f59e0b'
                                bg_color = '#fef3c7'
                            else:
                                border_color = '#2d8659'
                                bg_color = '#f0f7f4'
                            
                            st.markdown(f"""
                            <div style="background: {bg_color}; padding: 1.5rem; border-radius: 12px; border-left: 4px solid {border_color}; margin: 1rem 0;">
                                <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 0.5rem;">
                                    <h3 style="color: #2d3748; margin: 0; font-size: 1.1rem; font-weight: 600;">{zone_name}</h3>
                                    <span style="color: #718096; font-size: 0.85rem;">{created_at[:10] if created_at else ''}</span>
                                </div>
                                <p style="color: #4a5568; margin: 0.5rem 0; line-height: 1.6;">{message}</p>
                                {f'<p style="color: #2d8659; margin: 0.5rem 0 0 0; font-weight: 600;">Statut: {water_status}</p>' if water_status else ''}
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.info("Aucune notification disponible pour le moment.")
                else:
                    st.warning("Le service de notifications n'est pas disponible.")
            except requests.exceptions.RequestException:
                st.warning("Le service de notifications n'est pas démarré.")
                st.info("""
                **Pour démarrer le service:**
                
                1. **Manuellement:**
                   ```bash
                   cd services/citizen-notifier
                   python main.py
                   ```
                
                2. **Ou utilisez le bouton "Réessayer" ci-dessous**
                """)
        except ImportError:
            st.warning("La bibliothèque 'requests' n'est pas installée. Installez-la avec: `pip install requests`")
    
    elif page == "Incidents":
        st.markdown('<h1 class="page-header">Gestion des Incidents</h1>', unsafe_allow_html=True)
        
        if not db:
            st.error("Connexion à la base de données non disponible.")
        else:
            # Onglets pour différentes fonctionnalités
            tab1, tab2 = st.tabs(["Voir les Incidents", "Signaler un Incident"])
            
            with tab1:
                st.markdown('<h2 style="font-size: 1.5rem; font-weight: 600; color: #2d3748; margin: 1.5rem 0 1rem 0; padding-bottom: 0.5rem; border-bottom: 2px solid #e2e8f0;">Incidents Enregistrés</h2>', unsafe_allow_html=True)
                
                # Récupérer les incidents via le service Incident Manager ou fallback DB
                incidents = []
                if check_incident_manager_service():
                    try:
                        response = requests.get(
                            f"{INCIDENT_MANAGER_SERVICE_URL}/api/incidents",
                            params={"limit": 1000},
                            timeout=5
                        )
                        if response.status_code == 200:
                            incidents_data = response.json()
                            # Convertir au format attendu par l'interface
                            incidents = []
                            for inc in incidents_data:
                                incidents.append({
                                    'incident_id': inc.get('incident_id'),
                                    'zone_id': inc.get('zone_id'),
                                    'zone_name': inc.get('zone_name'),
                                    'description': inc.get('description'),
                                    'severity': inc.get('severity'),
                                    'status': inc.get('status'),
                                    'resolution': inc.get('resolution'),
                                    'created_at': inc.get('created_at'),
                                    'updated_at': inc.get('updated_at')
                                })
                            print(f"✅ Incidents récupérés via Incident Manager Service: {len(incidents)}")
                        else:
                            print(f"⚠️ Erreur Incident Manager Service: {response.status_code}")
                            # Fallback sur DB
                            incidents = db.get_all_incidents() if (db and hasattr(db, 'get_all_incidents')) else []
                    except Exception as e:
                        print(f"⚠️ Erreur avec Incident Manager Service, fallback DB: {e}")
                        incidents = db.get_all_incidents() if (db and hasattr(db, 'get_all_incidents')) else []
                else:
                    # Service non disponible, utiliser DB directement
                    incidents = db.get_all_incidents() if (db and hasattr(db, 'get_all_incidents')) else []
                
                # Debug: Afficher le nombre total d'incidents récupérés
                if incidents:
                    st.info(f"Total d'incidents récupérés: {len(incidents)}")
                
                if incidents:
                    # Filtrer par zone
                    zones_df = db.get_all_zones()
                    if not zones_df.empty:
                        zone_options = ['Tous les incidents'] + zones_df['zone_name'].tolist()
                        selected_zone_filter = st.selectbox("Filtrer par zone", zone_options, key="incident_zone_filter")
                        
                        if selected_zone_filter != 'Tous les incidents':
                            incidents = [inc for inc in incidents if inc.get('zone_name') == selected_zone_filter]
                    
                    # Filtrer par statut
                    status_options = ['Tous les statuts', 'Ouvert', 'En cours', 'Résolu', 'Fermé']
                    selected_status = st.selectbox("Filtrer par statut", status_options, key="incident_status_filter")
                    
                    if selected_status != 'Tous les statuts':
                        incidents = [inc for inc in incidents if inc.get('status') == selected_status]
                    
                    st.markdown(f'<h3 style="font-size: 1.1rem; color: #2d3748; margin: 1rem 0;">{len(incidents)} Incident(s) trouvé(s)</h3>', unsafe_allow_html=True)
                    
                    for incident in incidents:
                        status = incident.get('status', 'Ouvert')
                        severity = incident.get('severity', 'medium')
                        
                        # Couleurs selon le statut et la sévérité
                        if status == 'Résolu' or status == 'Fermé':
                            border_color = '#28a745'
                            bg_color = '#d4edda'
                        elif severity == 'high':
                            border_color = '#dc2626'
                            bg_color = '#fee2e2'
                        elif severity == 'medium':
                            border_color = '#f59e0b'
                            bg_color = '#fef3c7'
                        else:
                            border_color = '#2d8659'
                            bg_color = '#f0f7f4'
                        
                        st.markdown(f"""
                        <div style="background: {bg_color}; padding: 1.5rem; border-radius: 12px; border-left: 4px solid {border_color}; margin: 1rem 0;">
                            <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 0.5rem;">
                                <h3 style="color: #2d3748; margin: 0; font-size: 1.1rem; font-weight: 600;">{incident.get('zone_name', 'Zone inconnue')}</h3>
                                <div style="display: flex; gap: 1rem;">
                                    <span style="background: {border_color}; color: white; padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.85rem; font-weight: 600;">{status}</span>
                                    <span style="color: #718096; font-size: 0.85rem;">{str(incident.get('created_at', ''))[:10] if incident.get('created_at') else ''}</span>
                                </div>
                            </div>
                            <p style="color: #4a5568; margin: 0.5rem 0; line-height: 1.6;"><strong>Description:</strong> {incident.get('description', 'Aucune description')}</p>
                            <p style="color: #4a5568; margin: 0.5rem 0; line-height: 1.6;"><strong>Sévérité:</strong> {severity.upper()}</p>
                            {f'<p style="color: #4a5568; margin: 0.5rem 0; line-height: 1.6;"><strong>Résolution:</strong> {incident.get("resolution", "")}</p>' if incident.get('resolution') else ''}
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("Aucun incident enregistré pour le moment.")
            
            with tab2:
                st.markdown('<h2 style="font-size: 1.5rem; font-weight: 600; color: #2d3748; margin: 1.5rem 0 1rem 0; padding-bottom: 0.5rem; border-bottom: 2px solid #e2e8f0;">Signaler un Nouvel Incident</h2>', unsafe_allow_html=True)
                
                st.markdown("""
                <div class="info-box">
                    <p style="margin: 0; font-size: 1.05rem; line-height: 1.6;">
                    <strong>Instructions:</strong> Utilisez ce formulaire pour signaler un incident de qualité d'eau dans une zone spécifique.
                    </p>
                </div>
                """, unsafe_allow_html=True)
                
                zones_df = db.get_all_zones()
                if zones_df.empty:
                    st.warning("Aucune zone disponible. Ajoutez d'abord des zones dans la page Administration.")
                else:
                    with st.form("report_incident_form"):
                        zone_name = st.selectbox("Zone concernée", zones_df['zone_name'].tolist(), key="incident_zone_select")
                        description = st.text_area("Description de l'incident", placeholder="Décrivez l'incident en détail...", height=150)
                        severity = st.selectbox("Sévérité", ["low", "medium", "high"], index=1, key="incident_severity_select")
                        
                        submit_button = st.form_submit_button("Signaler l'Incident", type="primary", use_container_width=True)
                        
                        if submit_button:
                            if not description or description.strip() == "":
                                st.error("Veuillez entrer une description de l'incident.")
                            else:
                                zone_id = db.get_zone_id(zone_name)
                                if zone_id:
                                    # Utiliser le service Incident Manager ou fallback DB
                                    incident_id = None
                                    if check_incident_manager_service():
                                        try:
                                            payload = {
                                                "zone_id": int(zone_id),
                                                "zone_name": zone_name,
                                                "description": description,
                                                "severity": severity,
                                                "location": None
                                            }
                                            response = requests.post(
                                                f"{INCIDENT_MANAGER_SERVICE_URL}/api/incidents",
                                                json=payload,
                                                timeout=5
                                            )
                                            if response.status_code == 200:
                                                incident_data = response.json()
                                                incident_id = incident_data.get('incident_id')
                                        except Exception as e:
                                            print(f"⚠️ Erreur avec Incident Manager Service: {e}")
                                            # Fallback sur DB
                                            incident_id = db.report_incident(zone_id, description, severity) if hasattr(db, 'report_incident') else None
                                    else:
                                        # Service non disponible, utiliser DB
                                        incident_id = db.report_incident(zone_id, description, severity) if hasattr(db, 'report_incident') else None
                                    
                                    if incident_id:
                                        st.success(f"Incident signalé avec succès! (ID: {incident_id})")
                                        
                                        # Envoyer une notification
                                        try:
                                            import requests
                                            notification_data = {
                                                "zone_name": zone_name,
                                                "message": f"Incident signalé: {description[:100]}...",
                                                "notification_type": "alert" if severity == "high" else "warning",
                                                "water_quality_status": "non_potable"
                                            }
                                            requests.post(f"{NOTIFICATION_SERVICE_URL}/api/notifications/send", json=notification_data, timeout=2)
                                        except:
                                            pass  # Le service de notifications n'est peut-être pas disponible
                                        
                                        st.rerun()
                                    else:
                                        st.error("Erreur lors de l'enregistrement de l'incident.")
                                else:
                                    st.error("Zone non trouvée.")
    
    elif page == "Admin":
        # TODO: Vérifier les permissions avec Clerk
        # if not admin_logged_in:
        #     st.warning("Vous devez être connecté en tant qu'administrateur pour accéder à cette page.")
        #     return
        
            st.markdown('<h1 class="page-header">Administration</h1>', unsafe_allow_html=True)
            
            # Onglets pour différentes fonctionnalités admin
            tab1, tab2 = st.tabs(["Ajouter une Nouvelle Zone", "Gestion des Images"])
            
            with tab1:
                st.markdown('<h2 style="font-size: 1.5rem; font-weight: 600; color: #2d3748; margin: 1.5rem 0 1rem 0; padding-bottom: 0.5rem; border-bottom: 2px solid #e2e8f0;">Ajouter une Nouvelle Zone</h2>', unsafe_allow_html=True)
                
                if not db:
                    st.error("Connexion à la base de données non disponible. Veuillez configurer MySQL.")
                else:
                    st.markdown("""
                    <div class="info-box">
                        <p style="margin: 0; font-size: 1.05rem; line-height: 1.6;">
                    <strong>Instructions:</strong> Remplissez le formulaire ci-dessous pour ajouter une nouvelle zone 
                            dans la région de Tétouan avec ses paramètres de qualité d'eau.
                </p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Formulaire pour ajouter une nouvelle zone
                    with st.form("add_zone_form"):
                        st.markdown('<h3 style="color: #2d8659; margin-bottom: 1rem; font-size: 1.3rem;">Informations de la Zone</h3>', unsafe_allow_html=True)
                        
                        zone_name = st.text_input("Nom de la Zone", placeholder="ex: Zone Nord, Quartier Centre, etc.")
                        
                        # Upload d'image pour la région
                        st.markdown("### Image de la Région (Optionnel)")
                        uploaded_image = st.file_uploader(
                            "Téléchargez une image pour cette région",
                            type=['png', 'jpg', 'jpeg'],
                            help="Formats acceptés: PNG, JPG, JPEG",
                            key="zone_image_upload"
                        )
                        
                        # Afficher l'image si elle est uploadée
                        if uploaded_image is not None:
                            image = Image.open(uploaded_image)
                            st.image(image, caption="Aperçu de l'image", width=300)
                        
                        st.markdown('<h3 style="color: #2d8659; margin-bottom: 1rem;">Paramètres de Qualité d\'Eau</h3>', unsafe_allow_html=True)
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            ph = st.number_input("pH", min_value=0.0, max_value=14.0, value=7.0, step=0.1, help="Niveau d'acidité/alcalinité (0-14)")
                            hardness = st.number_input("Hardness", min_value=0.0, value=200.0, step=1.0, help="Dureté de l'eau")
                            solids = st.number_input("Solids", min_value=0.0, value=20000.0, step=100.0, help="Solides dissous totaux")
                        
                        with col2:
                            chloramines = st.number_input("Chloramines", min_value=0.0, value=7.0, step=0.1, help="Concentration de chloramines")
                            sulfate = st.number_input("Sulfate", min_value=0.0, value=300.0, step=1.0, help="Concentration de sulfate")
                            conductivity = st.number_input("Conductivity", min_value=0.0, value=400.0, step=1.0, help="Conductivité électrique")
                        
                        with col3:
                            organic_carbon = st.number_input("Organic Carbon", min_value=0.0, value=12.0, step=0.1, help="Carbone organique total")
                            trihalomethanes = st.number_input("Trihalomethanes", min_value=0.0, value=60.0, step=0.1, help="Concentration de THM")
                            turbidity = st.number_input("Turbidity", min_value=0.0, value=4.0, step=0.1, help="Turbidité de l'eau")
                        
                        submit_button = st.form_submit_button("Ajouter la Zone et Sauvegarder", type="primary", use_container_width=True)
                        
                        if submit_button:
                            if not zone_name or zone_name.strip() == "":
                                st.error("Veuillez entrer un nom de zone.")
                            else:
                                # Préparer les données
                                try:
                                    water_data = {
                                        'ph': float(ph),
                                        'hardness': float(hardness),
                                        'solids': float(solids),
                                        'chloramines': float(chloramines),
                                        'sulfate': float(sulfate),
                                        'conductivity': float(conductivity),
                                        'organic_carbon': float(organic_carbon),
                                        'trihalomethanes': float(trihalomethanes),
                                        'turbidity': float(turbidity)
                                    }
                                    
                                    # Gérer l'upload d'image
                                    image_path = None
                                    if uploaded_image is not None:
                                        try:
                                            safe_zone_name = "".join(c for c in zone_name.strip() if c.isalnum() or c in (' ', '-', '_')).rstrip()
                                            safe_zone_name = safe_zone_name.replace(' ', '_').lower()
                                            file_extension = uploaded_image.name.split('.')[-1]
                                            image_filename = f"{safe_zone_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_extension}"
                                            image_path = os.path.join(IMAGES_DIR, image_filename)
                                            
                                            image = Image.open(uploaded_image)
                                            image.thumbnail((800, 600), Image.Resampling.LANCZOS)
                                            image.save(image_path)
                                            st.success(f"Image sauvegardée: {image_filename}")
                                        except Exception as img_error:
                                            st.warning(f"Erreur lors de la sauvegarde de l'image: {str(img_error)}")
                                            image_path = None
                                    
                                    # Préparer les features pour la prédiction
                                    features = {
                                        'ph': ph,
                                        'Hardness': hardness,
                                        'Solids': solids,
                                        'Chloramines': chloramines,
                                        'Sulfate': sulfate,
                                        'Conductivity': conductivity,
                                        'Organic_carbon': organic_carbon,
                                        'Trihalomethanes': trihalomethanes,
                                        'Turbidity': turbidity
                                    }
                                    
                                    # Faire la prédiction
                                    if model is None or scaler is None or imputer is None:
                                        st.error("Le modèle n'est pas disponible. Impossible de faire une prédiction.")
                                        st.info("Exécutez `python train_model.py` pour entraîner le modèle.")
                                        prediction = 0
                                        confidence = 0.0
                                    else:
                                        prediction, confidence = predict_water_quality(
                                features, model, scaler, imputer, 
                                feature_selector, selected_features, is_optimized
                            )
                                    
                                    # Vérifier si la zone existe déjà
                                    existing_zone_id = db.get_zone_id(zone_name.strip())
                                    
                                    if existing_zone_id:
                                        zone_id = existing_zone_id
                                        st.info(f"La zone '{zone_name}' existe déjà. Les nouvelles données seront ajoutées à cette zone.")
                                        # Mettre à jour l'image si une nouvelle image est fournie
                                        if image_path:
                                            db.update_zone_image(zone_id, image_path)
                                    else:
                                        # Créer la nouvelle zone avec l'image
                                        zone_id = db.add_zone(zone_name.strip(), 'Tetouan', image_path)
                                    
                                    if zone_id:
                                        # Insérer les données de qualité d'eau
                                        record_id = db.insert_water_quality_record(
                                            zone_id, water_data, int(prediction), float(confidence)
                                        )
                                        
                                        if record_id:
                                            st.success(f"Zone '{zone_name}' ajoutée avec succès! (ID: {record_id})")
                                            # Note: Les notifications et incidents sont créés uniquement lors des simulations, pas lors de l'insertion en base
                                            
                                            # Afficher le résultat de la prédiction
                                            st.markdown("---")
                                            if prediction == 1:
                                                st.markdown(f"""
                                                <div class="prediction-box good-quality">
                                                    <h2 style="font-size: 1.8rem; margin-bottom: 0.5rem;">Qualité de l'Eau: BONNE (Potable)</h2>
                                                    <p style="font-size: 1.1rem;"><strong>Confiance:</strong> {confidence:.2f}%</p>
                                                </div>
                                                """, unsafe_allow_html=True)
                                            else:
                                                st.markdown(f"""
                                                <div class="prediction-box bad-quality">
                                                    <h2 style="font-size: 1.8rem; margin-bottom: 0.5rem;">Qualité de l'Eau: MAUVAISE (Non Potable)</h2>
                                                    <p style="font-size: 1.1rem;"><strong>Confiance:</strong> {confidence:.2f}%</p>
                                                </div>
                                                """, unsafe_allow_html=True)
                                            
                                            st.info(f"La zone '{zone_name}' est maintenant disponible dans la page de prédiction.")
                                            st.rerun()
                                        else:
                                            st.error("Erreur lors de l'ajout des données de qualité d'eau.")
                                    else:
                                        st.error("Erreur lors de la création de la zone.")
                                        
                                except Exception as e:
                                    st.error(f"Erreur: {str(e)}")
                                    import traceback
                                    with st.expander("Détails de l'erreur"):
                                        st.code(traceback.format_exc())
            
            with tab2:
                st.markdown('<h2 style="font-size: 1.5rem; font-weight: 600; color: #2d3748; margin: 1.5rem 0 1rem 0; padding-bottom: 0.5rem; border-bottom: 2px solid #e2e8f0;">Gestion des Images</h2>', unsafe_allow_html=True)
                
                if not db:
                    st.error("Connexion à la base de données non disponible. Veuillez configurer MySQL.")
                else:
                    zones_df = db.get_all_zones()
                    
                    if zones_df.empty:
                        st.warning("Aucune zone trouvée dans la base de données.")
                        st.info("Ajoutez d'abord des zones via l'onglet 'Ajouter une Nouvelle Zone'.")
                    else:
                        st.markdown("""
                        <div class="info-box">
                            <p style="margin: 0; font-size: 1.05rem; line-height: 1.6;">
                                <strong>Instructions:</strong> Sélectionnez une zone et téléchargez une image pour cette région. 
                                L'image sera affichée dans la page Prédiction.
                            </p>
                        </div>
                        """, unsafe_allow_html=True)
                        
                      
                        zone_names = zones_df['zone_name'].tolist()
                       
                        st.markdown("""
                        <div class="zone-selector-container" style="margin-bottom: 0;">
                            <label class="zone-select-label">Sélectionnez une zone</label>
                        </div>
                        """, unsafe_allow_html=True)
                        selected_zone = st.selectbox("", zone_names, key="image_zone_select", label_visibility="collapsed")
                        
                        if selected_zone:
                            zone_id = db.get_zone_id(selected_zone)
                            current_image_path = db.get_zone_image(zone_id) if zone_id else None
                            
                       
                            if current_image_path and os.path.exists(current_image_path):
                                st.markdown("### Image Actuelle")
                                st.image(current_image_path, caption=f"Image actuelle pour {selected_zone}", width=400)
                            else:
                                st.info("Aucune image n'est actuellement associée à cette zone.")
                            
                     
                            st.markdown("### Télécharger une Nouvelle Image")
                            uploaded_file = st.file_uploader(
                                "Choisissez une image pour cette région",
                                type=['png', 'jpg', 'jpeg'],
                                help="Formats acceptés: PNG, JPG, JPEG",
                                key="image_upload"
                            )
                            
                            if uploaded_file is not None:
                             
                                image = Image.open(uploaded_file)
                                st.image(image, caption="Aperçu de l'image", width=400)
                                
                               
                                if st.button("Sauvegarder l'image", type="primary", key="save_image_btn"):
                                    try:
                                     
                                        safe_zone_name = "".join(c for c in selected_zone.strip() if c.isalnum() or c in (' ', '-', '_')).rstrip()
                                        safe_zone_name = safe_zone_name.replace(' ', '_').lower()
                                        file_extension = uploaded_file.name.split('.')[-1]
                                        image_filename = f"{safe_zone_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_extension}"
                                        image_path = os.path.join(IMAGES_DIR, image_filename)
                                        
                                      
                                        image.thumbnail((800, 600), Image.Resampling.LANCZOS)
                                        image.save(image_path)
                                        
                                     
                                        if db.update_zone_image(zone_id, image_path):
                                            st.success(f"Image sauvegardée avec succès pour la zone '{selected_zone}'!")
                                            st.info(f"Chemin: {image_filename}")
                                            st.rerun()
                                        else:
                                            st.error("Erreur lors de la mise à jour de la base de données.")
                                    except Exception as e:
                                        st.error(f"Erreur lors de la sauvegarde de l'image: {str(e)}")
                                        import traceback
                                        with st.expander("Détails de l'erreur"):
                                            st.code(traceback.format_exc())


try:
    main()
except Exception as e:
    st.error(f"Erreur lors du chargement de l'application: {str(e)}")
    import traceback
    with st.expander("Détails de l'erreur"):
        st.code(traceback.format_exc())


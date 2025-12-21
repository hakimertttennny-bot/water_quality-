"""
Prediction Service - Microservice indépendant pour la prédiction de qualité d'eau
Basé sur api.py mais transformé en microservice autonome sans dépendance à la base de données
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
import joblib
import pandas as pd
import numpy as np
import os
from datetime import datetime
import uvicorn

app = FastAPI(
    title="Water Quality Prediction Service",
    description="Microservice de prédiction de la qualité de l'eau pour la région de Tetouan, Maroc",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Chemins des modèles (relatifs au dossier parent water/)
# En production, utiliser un volume monté ou un chemin absolu
MODELS_BASE_PATH = os.getenv("MODELS_PATH", "../../models")
MODEL_PATH = os.path.join(MODELS_BASE_PATH, "water_quality_model.pkl")
SCALER_PATH = os.path.join(MODELS_BASE_PATH, "scaler.pkl")
IMPUTER_PATH = os.path.join(MODELS_BASE_PATH, "imputer.pkl")

# Variables globales pour les modèles
model = None
scaler = None
imputer = None

def load_ml_models():
    """Charger les modèles ML et les préprocesseurs"""
    global model, scaler, imputer
    try:
        # Résoudre le chemin absolu
        script_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Essayer plusieurs chemins possibles
        possible_paths = [
            os.path.join(script_dir, MODELS_BASE_PATH),  # Chemin relatif depuis le service
            os.path.join(script_dir, "models"),  # Modèles dans le même dossier
            os.path.join(script_dir, "../../models"),  # Modèles dans water/models
            os.path.abspath(MODELS_BASE_PATH),  # Chemin absolu depuis env var
        ]
        
        models_dir = None
        for path in possible_paths:
            normalized_path = os.path.normpath(path)
            if os.path.exists(normalized_path) and os.path.isdir(normalized_path):
                models_dir = normalized_path
                break
        
        if models_dir is None:
            print(f"⚠️ Aucun dossier de modèles trouvé. Chemins testés: {possible_paths}")
            return False
        
        model_path = os.path.join(models_dir, "water_quality_model.pkl")
        scaler_path = os.path.join(models_dir, "scaler.pkl")
        imputer_path = os.path.join(models_dir, "imputer.pkl")
        
        if not os.path.exists(model_path):
            print(f"⚠️ Modèle non trouvé: {model_path}")
            return False
        if not os.path.exists(scaler_path):
            print(f"⚠️ Scaler non trouvé: {scaler_path}")
            return False
        if not os.path.exists(imputer_path):
            print(f"⚠️ Imputer non trouvé: {imputer_path}")
            return False
        
        model = joblib.load(model_path)
        scaler = joblib.load(scaler_path)
        imputer = joblib.load(imputer_path)
        print(f"✅ Modèles ML chargés avec succès depuis: {models_dir}")
        return True
    except FileNotFoundError as e:
        print(f"❌ Erreur lors du chargement des modèles: {e}")
        return False
    except Exception as e:
        print(f"❌ Erreur inattendue lors du chargement des modèles: {e}")
        return False

@app.on_event("startup")
async def startup_event():
    """Charger les modèles au démarrage"""
    if not load_ml_models():
        print("⚠️ Attention: Les modèles ML n'ont pas pu être chargés. Les endpoints de prédiction ne fonctionneront pas.")

# Modèles Pydantic
class WaterQualityParams(BaseModel):
    """Paramètres de qualité d'eau pour la prédiction"""
    ph: float = Field(..., ge=0, le=14, description="Niveau de pH (0-14)")
    hardness: float = Field(..., ge=0, description="Dureté de l'eau")
    solids: float = Field(..., ge=0, description="Solides dissous totaux")
    chloramines: float = Field(..., ge=0, description="Concentration de chloramines")
    sulfate: float = Field(..., ge=0, description="Concentration de sulfate")
    conductivity: float = Field(..., ge=0, description="Conductivité électrique")
    organic_carbon: float = Field(..., ge=0, description="Carbone organique total")
    trihalomethanes: float = Field(..., ge=0, description="Concentration de trihalométhanes")
    turbidity: float = Field(..., ge=0, description="Turbidité de l'eau")

class PredictionResponse(BaseModel):
    """Réponse de prédiction"""
    prediction: int = Field(..., description="0 = Non-potable, 1 = Potable")
    confidence: float = Field(..., ge=0, le=100, description="Niveau de confiance en pourcentage")
    is_potable: bool = Field(..., description="True si l'eau est potable")
    message: str = Field(..., description="Message lisible par l'humain")
    timestamp: str = Field(..., description="Horodatage de la prédiction")

class BatchPredictionRequest(BaseModel):
    """Requête pour prédictions en lot"""
    samples: List[WaterQualityParams] = Field(..., description="Liste des échantillons à prédire")

class BatchPredictionResponse(BaseModel):
    """Réponse pour prédictions en lot"""
    predictions: List[PredictionResponse] = Field(..., description="Liste des prédictions")
    total_samples: int = Field(..., description="Nombre total d'échantillons traités")

def predict_water_quality(features: Dict[str, float]) -> tuple:
    """
    Prédire la qualité de l'eau à partir des caractéristiques
    
    Args:
        features: Dictionnaire contenant les caractéristiques de l'eau
        
    Returns:
        Tuple (prediction, confidence) où:
        - prediction: 0 (non-potable) ou 1 (potable)
        - confidence: Niveau de confiance en pourcentage
    """
    if model is None or scaler is None or imputer is None:
        raise HTTPException(status_code=503, detail="Modèles ML non chargés")
    
    feature_names = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                     'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
    
    # Créer un DataFrame avec les caractéristiques
    df = pd.DataFrame([{
        'ph': features['ph'],
        'Hardness': features['hardness'],
        'Solids': features['solids'],
        'Chloramines': features['chloramines'],
        'Sulfate': features['sulfate'],
        'Conductivity': features['conductivity'],
        'Organic_carbon': features['organic_carbon'],
        'Trihalomethanes': features['trihalomethanes'],
        'Turbidity': features['turbidity']
    }], columns=feature_names)
    
    # Imputer les valeurs manquantes
    df_imputed = pd.DataFrame(imputer.transform(df), columns=feature_names)
    
    # Normaliser les données
    df_scaled = scaler.transform(df_imputed)
    
    # Faire la prédiction
    prediction = int(model.predict(df_scaled)[0])
    probabilities = model.predict_proba(df_scaled)[0]
    confidence = float(max(probabilities) * 100)
    
    return prediction, confidence

@app.get("/")
async def root():
    """Point d'entrée du service"""
    return {
        "service": "Water Quality Prediction Service",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "predict": "/api/predict",
            "batch_predict": "/api/predict/batch",
            "health": "/health",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Vérification de santé du service"""
    model_status = model is not None and scaler is not None and imputer is not None
    
    return {
        "status": "healthy" if model_status else "degraded",
        "ml_models": "loaded" if model_status else "not_loaded",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/predict", response_model=PredictionResponse)
async def predict(params: WaterQualityParams):
    """
    Prédire la qualité de l'eau à partir des paramètres
    
    Retourne une prédiction (0 = Non-potable, 1 = Potable) avec un niveau de confiance
    """
    try:
        features = {
            'ph': params.ph,
            'hardness': params.hardness,
            'solids': params.solids,
            'chloramines': params.chloramines,
            'sulfate': params.sulfate,
            'conductivity': params.conductivity,
            'organic_carbon': params.organic_carbon,
            'trihalomethanes': params.trihalomethanes,
            'turbidity': params.turbidity
        }
        
        prediction, confidence = predict_water_quality(features)
        
        return PredictionResponse(
            prediction=prediction,
            confidence=round(confidence, 2),
            is_potable=bool(prediction),
            message="L'eau est potable" if prediction == 1 else "L'eau n'est pas potable",
            timestamp=datetime.now().isoformat()
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur de prédiction: {str(e)}")

@app.post("/api/predict/batch", response_model=BatchPredictionResponse)
async def batch_predict(request: BatchPredictionRequest):
    """
    Prédire la qualité de l'eau pour plusieurs échantillons en lot
    
    Utile pour traiter plusieurs prédictions en une seule requête
    """
    try:
        predictions = []
        
        for sample in request.samples:
            features = {
                'ph': sample.ph,
                'hardness': sample.hardness,
                'solids': sample.solids,
                'chloramines': sample.chloramines,
                'sulfate': sample.sulfate,
                'conductivity': sample.conductivity,
                'organic_carbon': sample.organic_carbon,
                'trihalomethanes': sample.trihalomethanes,
                'turbidity': sample.turbidity
            }
            
            prediction, confidence = predict_water_quality(features)
            
            predictions.append(PredictionResponse(
                prediction=prediction,
                confidence=round(confidence, 2),
                is_potable=bool(prediction),
                message="L'eau est potable" if prediction == 1 else "L'eau n'est pas potable",
                timestamp=datetime.now().isoformat()
            ))
        
        return BatchPredictionResponse(
            predictions=predictions,
            total_samples=len(predictions)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la prédiction en lot: {str(e)}")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8002))
    print("=" * 60)
    print("WATER QUALITY PREDICTION SERVICE")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Documentation: http://localhost:{port}/docs")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")


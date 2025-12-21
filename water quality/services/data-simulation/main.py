"""
Data Simulation Service - Microservice indépendant pour la simulation de données de qualité d'eau
Basé sur simulate.py mais transformé en microservice FastAPI autonome
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uvicorn
import pandas as pd
import numpy as np
import random
import os

app = FastAPI(
    title="Data Simulation Service",
    description="Microservice de simulation de données de qualité d'eau",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class WaterData(BaseModel):
    """Modèle pour les données de qualité d'eau simulées"""
    ph: float
    Hardness: float
    Solids: float
    Chloramines: float
    Sulfate: float
    Conductivity: float
    Organic_carbon: float
    Trihalomethanes: float
    Turbidity: float
    timestamp: Optional[str] = None

class SimulationRequest(BaseModel):
    """Modèle pour demander une simulation"""
    include_anomaly: bool = Field(default=False, description="Forcer une anomalie (eau non potable)")
    zone_name: Optional[str] = Field(None, description="Nom de la zone (optionnel)")

class SimulationResponse(BaseModel):
    """Réponse avec les données simulées"""
    data: WaterData
    zone_name: Optional[str] = None
    is_anomaly: bool = False

# Stockage en mémoire pour l'historique (similaire à simulate.py)
data_store: List[dict] = []

def generate_single_water_sample(include_anomaly: bool = False) -> dict:
    """
    Génère UNE seule valeur aléatoire de qualité d'eau
    Basé sur la fonction de simulate.py
    
    Args:
        include_anomaly: Si True, force une anomalie. Si False, 20% de chance d'anomalie
    
    Returns:
        Dict avec les valeurs générées
    """
    # Probabilité d'anomalie (20% par défaut)
    is_anomaly = random.random() < 0.2 if not include_anomaly else include_anomaly
    
    if is_anomaly:
        # Valeurs pour eau non potable (anomalie)
        data = {
            'ph': round(random.uniform(4.0, 6.0) if random.random() < 0.5 else random.uniform(8.5, 10.0), 2),
            'Hardness': round(random.uniform(250.0, 500.0), 1),
            'Solids': round(random.uniform(30000.0, 50000.0), 0),
            'Chloramines': round(random.uniform(8.0, 15.0), 2),
            'Sulfate': round(random.uniform(400.0, 500.0), 1),
            'Conductivity': round(random.uniform(500.0, 800.0), 1),
            'Organic_carbon': round(random.uniform(15.0, 30.0), 2),
            'Trihalomethanes': round(random.uniform(70.0, 120.0), 2),
            'Turbidity': round(random.uniform(5.0, 10.0), 2),
            'timestamp': datetime.now().isoformat()
        }
    else:
        # Valeurs pour eau potable normale
        data = {
            'ph': round(random.uniform(6.5, 8.5), 2),
            'Hardness': round(random.uniform(100.0, 200.0), 1),
            'Solids': round(random.uniform(10000.0, 20000.0), 0),
            'Chloramines': round(random.uniform(4.0, 8.0), 2),
            'Sulfate': round(random.uniform(200.0, 350.0), 1),
            'Conductivity': round(random.uniform(300.0, 500.0), 1),
            'Organic_carbon': round(random.uniform(8.0, 15.0), 2),
            'Trihalomethanes': round(random.uniform(40.0, 70.0), 2),
            'Turbidity': round(random.uniform(0.5, 4.0), 2),
            'timestamp': datetime.now().isoformat()
        }
    
    return data, is_anomaly

@app.get("/")
async def root():
    """Point d'entrée du service"""
    return {
        "service": "Data Simulation Service",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "simulate": "/api/simulate",
            "data": "/api/data",
            "health": "/health",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Vérification de santé du service"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "data_store_size": len(data_store)
    }

@app.post("/api/simulate", response_model=SimulationResponse)
async def simulate_data(request: SimulationRequest):
    """
    Simule une donnée de qualité d'eau
    
    Cette fonction correspond à la fonction generate_single_water_sample de simulate.py
    """
    try:
        data_dict, is_anomaly = generate_single_water_sample(include_anomaly=request.include_anomaly)
        
        # Créer l'objet WaterData
        water_data = WaterData(**data_dict)
        
        # Ajouter au store avec zone_name si fourni
        data_with_zone = {
            **data_dict,
            "zone_name": request.zone_name,
            "is_anomaly": is_anomaly
        }
        data_store.append(data_with_zone)
        
        # Garder seulement les 100 dernières (comme dans simulate.py)
        if len(data_store) > 100:
            data_store.pop(0)
        
        return SimulationResponse(
            data=water_data,
            zone_name=request.zone_name,
            is_anomaly=is_anomaly
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la simulation: {str(e)}")

@app.get("/api/data", response_model=List[WaterData])
async def get_data(limit: int = 100, zone_name: Optional[str] = None):
    """
    Récupère l'historique des données simulées
    
    Cette fonction correspond à get_data_store de simulate.py
    """
    try:
        filtered_data = data_store.copy()
        
        if zone_name:
            filtered_data = [d for d in filtered_data if d.get("zone_name") == zone_name]
        
        # Trier par timestamp décroissant et limiter
        filtered_data.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        filtered_data = filtered_data[:limit]
        
        # Retourner sans zone_name et is_anomaly pour le modèle WaterData
        result = []
        for item in filtered_data:
            data_copy = {k: v for k, v in item.items() if k not in ["zone_name", "is_anomaly"]}
            result.append(WaterData(**data_copy))
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la récupération des données: {str(e)}")

@app.delete("/api/data")
async def clear_data():
    """
    Vide le stockage de données (pour les tests)
    """
    global data_store
    count = len(data_store)
    data_store.clear()
    return {"message": "Données supprimées avec succès", "count": count}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8001))
    print("=" * 60)
    print("DATA SIMULATION SERVICE")
    print("=" * 60)
    print(f"Port: {port}")
    print(f"Documentation: http://localhost:{port}/docs")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")


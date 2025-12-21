"""
REST API for Water Quality Prediction System
FastAPI-based API for external applications to interact with the water quality system
"""
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
import joblib
import pandas as pd
import numpy as np
from database import WaterQualityDB
import os
from datetime import datetime


app = FastAPI(
    title="Water Quality Prediction API",
    description="API for predicting water quality in Tetouan region, Morocco",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@gmail.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


MODEL_PATH = "models/water_quality_model.pkl"
SCALER_PATH = "models/scaler.pkl"
IMPUTER_PATH = "models/imputer.pkl"

model = None
scaler = None
imputer = None

def load_ml_models():
    """Load ML model and preprocessors"""
    global model, scaler, imputer
    try:
        model = joblib.load(MODEL_PATH)
        scaler = joblib.load(SCALER_PATH)
        imputer = joblib.load(IMPUTER_PATH)
        return True
    except FileNotFoundError as e:
        print(f"Error loading models: {e}")
        return False


@app.on_event("startup")
async def startup_event():
    if not load_ml_models():
        print("⚠️ Warning: ML models not loaded. Prediction endpoints will not work.")


db = WaterQualityDB()

class WaterQualityParams(BaseModel):
    """Water quality parameters for prediction"""
    ph: float = Field(..., ge=0, le=14, description="pH level (0-14)")
    hardness: float = Field(..., ge=0, description="Water hardness")
    solids: float = Field(..., ge=0, description="Total dissolved solids")
    chloramines: float = Field(..., ge=0, description="Chloramines concentration")
    sulfate: float = Field(..., ge=0, description="Sulfate concentration")
    conductivity: float = Field(..., ge=0, description="Electrical conductivity")
    organic_carbon: float = Field(..., ge=0, description="Total organic carbon")
    trihalomethanes: float = Field(..., ge=0, description="Trihalomethanes concentration")
    turbidity: float = Field(..., ge=0, description="Water turbidity")

class PredictionResponse(BaseModel):
    """Prediction response model"""
    prediction: int = Field(..., description="0 = Non-potable, 1 = Potable")
    confidence: float = Field(..., ge=0, le=100, description="Prediction confidence percentage")
    is_potable: bool = Field(..., description="True if water is potable")
    message: str = Field(..., description="Human-readable message")

class ZoneCreate(BaseModel):
    """Model for creating a new zone"""
    zone_name: str = Field(..., min_length=1, description="Name of the zone")
    region: str = Field(default="Tetouan", description="Region name")
    water_params: WaterQualityParams = Field(..., description="Water quality parameters")

class ZoneResponse(BaseModel):
    """Zone information response"""
    zone_id: int
    zone_name: str
    region: str
    created_at: Optional[str] = None

class WaterQualityRecord(BaseModel):
    """Water quality record"""
    record_id: int
    zone_id: int
    zone_name: str
    ph: float
    hardness: float
    solids: float
    chloramines: float
    sulfate: float
    conductivity: float
    organic_carbon: float
    trihalomethanes: float
    turbidity: float
    predicted_potability: int
    prediction_confidence: float
    recorded_at: str

class StatisticsResponse(BaseModel):
    """Statistics response"""
    total_records: int
    avg_potability: float
    avg_confidence: float
    avg_ph: float
    avg_hardness: float
    avg_turbidity: float

class AdminAuth(BaseModel):
    """Admin authentication model"""
    email: str
    password: str


def verify_admin(authorization: Optional[str] = Header(None)):
    """Verify admin authentication"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header required")
    
    try:
      
        if authorization == f"Bearer {ADMIN_PASSWORD}":
            return True
        else:
            raise HTTPException(status_code=401, detail="Invalid authorization token")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid authorization header")

def predict_water_quality(features: Dict[str, float]) -> tuple:
    """Predict water quality from features"""
    if model is None or scaler is None or imputer is None:
        raise HTTPException(status_code=503, detail="ML models not loaded")
    
    feature_names = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                     'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
    
   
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
    
  
    df_imputed = pd.DataFrame(imputer.transform(df), columns=feature_names)
    
  
    df_scaled = scaler.transform(df_imputed)
    
  
    prediction = int(model.predict(df_scaled)[0])
    probabilities = model.predict_proba(df_scaled)[0]
    confidence = float(max(probabilities) * 100)
    
    return prediction, confidence



@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Water Quality Prediction API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_status = False
    model_status = model is not None and scaler is not None and imputer is not None
    
    try:
        if db.connection is None or not db.connection.is_connected():
            db.connect()
        db_status = db.connection is not None and db.connection.is_connected()
    except Exception:
        pass
    
    return {
        "status": "healthy" if (db_status and model_status) else "degraded",
        "database": "connected" if db_status else "disconnected",
        "ml_models": "loaded" if model_status else "not_loaded",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/predict", response_model=PredictionResponse)
async def predict(params: WaterQualityParams):
    """
    Predict water quality from parameters
    
    Returns prediction (0 = Non-potable, 1 = Potable) with confidence level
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
            message="Water is potable" if prediction == 1 else "Water is not potable"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")

@app.get("/api/zones", response_model=List[ZoneResponse])
async def get_zones():
    """Get all zones"""
    try:
        if db.connection is None or not db.connection.is_connected():
            db.connect()
        
        zones_df = db.get_all_zones()
        
        if zones_df.empty:
            return []
        
        zones = []
        for _, row in zones_df.iterrows():
            zones.append(ZoneResponse(
                zone_id=int(row['zone_id']),
                zone_name=str(row['zone_name']),
                region=str(row['region']),
                created_at=row['created_at'].isoformat() if pd.notna(row.get('created_at')) else None
            ))
        
        return zones
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching zones: {str(e)}")

@app.get("/api/zones/{zone_id}/latest", response_model=WaterQualityRecord)
async def get_latest_zone_data(zone_id: int):
    """Get latest water quality data for a zone"""
    try:
        if db.connection is None or not db.connection.is_connected():
            db.connect()
        
        water_data = db.get_latest_zone_water_data(zone_id)
        
        if water_data is None:
            raise HTTPException(status_code=404, detail=f"No data found for zone {zone_id}")
        
       
        zone_info = db.get_all_zones()
        zone_name = zone_info[zone_info['zone_id'] == zone_id]['zone_name'].values[0] if not zone_info.empty else "Unknown"
        
    
        records_df = db.get_zone_records(zone_id, limit=1)
        if records_df.empty:
            raise HTTPException(status_code=404, detail=f"No records found for zone {zone_id}")
        
        record = records_df.iloc[0]
        
        return WaterQualityRecord(
            record_id=int(record['record_id']),
            zone_id=int(record['zone_id']),
            zone_name=str(record['zone_name']),
            ph=float(record['ph']),
            hardness=float(record['hardness']),
            solids=float(record['solids']),
            chloramines=float(record['chloramines']),
            sulfate=float(record['sulfate']),
            conductivity=float(record['conductivity']),
            organic_carbon=float(record['organic_carbon']),
            trihalomethanes=float(record['trihalomethanes']),
            turbidity=float(record['turbidity']),
            predicted_potability=int(record['predicted_potability']),
            prediction_confidence=float(record['prediction_confidence']),
            recorded_at=record['recorded_at'].isoformat() if pd.notna(record.get('recorded_at')) else datetime.now().isoformat()
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching zone data: {str(e)}")

@app.get("/api/zones/{zone_id}/records", response_model=List[WaterQualityRecord])
async def get_zone_records(zone_id: int, limit: int = 100):
    """Get water quality records for a zone"""
    try:
        if db.connection is None or not db.connection.is_connected():
            db.connect()
        
        records_df = db.get_zone_records(zone_id, limit=limit)
        
        if records_df.empty:
            return []
        
        records = []
        for _, record in records_df.iterrows():
            records.append(WaterQualityRecord(
                record_id=int(record['record_id']),
                zone_id=int(record['zone_id']),
                zone_name=str(record['zone_name']),
                ph=float(record['ph']),
                hardness=float(record['hardness']),
                solids=float(record['solids']),
                chloramines=float(record['chloramines']),
                sulfate=float(record['sulfate']),
                conductivity=float(record['conductivity']),
                organic_carbon=float(record['organic_carbon']),
                trihalomethanes=float(record['trihalomethanes']),
                turbidity=float(record['turbidity']),
                predicted_potability=int(record['predicted_potability']),
                prediction_confidence=float(record['prediction_confidence']),
                recorded_at=record['recorded_at'].isoformat() if pd.notna(record.get('recorded_at')) else datetime.now().isoformat()
            ))
        
        return records
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching records: {str(e)}")

@app.get("/api/zones/{zone_id}/statistics", response_model=StatisticsResponse)
async def get_zone_statistics(zone_id: int):
    """Get statistics for a zone"""
    try:
        if db.connection is None or not db.connection.is_connected():
            db.connect()
        
        stats = db.get_zone_statistics(zone_id)
        
        if not stats:
            raise HTTPException(status_code=404, detail=f"No statistics found for zone {zone_id}")
        
        return StatisticsResponse(
            total_records=int(stats.get('total_records', 0)),
            avg_potability=float(stats.get('avg_potability', 0)),
            avg_confidence=float(stats.get('avg_confidence', 0)),
            avg_ph=float(stats.get('avg_ph', 0)),
            avg_hardness=float(stats.get('avg_hardness', 0)),
            avg_turbidity=float(stats.get('avg_turbidity', 0))
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching statistics: {str(e)}")

@app.post("/api/zones", response_model=Dict)
async def create_zone(zone_data: ZoneCreate, admin: bool = Depends(verify_admin)):
    """
    Create a new zone with water quality parameters (Admin only)
    
    Requires Authorization header: Bearer {ADMIN_PASSWORD}
    """
    try:
        if db.connection is None or not db.connection.is_connected():
            db.connect()
        
        # Check if zone already exists
        existing_zone_id = db.get_zone_id(zone_data.zone_name.strip())
        
        if existing_zone_id:
            zone_id = existing_zone_id
        else:
            # Create new zone
            zone_id = db.add_zone(zone_data.zone_name.strip(), zone_data.region)
        
        if not zone_id:
            raise HTTPException(status_code=500, detail="Failed to create or retrieve zone")
        
        # Prepare water data
        water_data = {
            'ph': zone_data.water_params.ph,
            'hardness': zone_data.water_params.hardness,
            'solids': zone_data.water_params.solids,
            'chloramines': zone_data.water_params.chloramines,
            'sulfate': zone_data.water_params.sulfate,
            'conductivity': zone_data.water_params.conductivity,
            'organic_carbon': zone_data.water_params.organic_carbon,
            'trihalomethanes': zone_data.water_params.trihalomethanes,
            'turbidity': zone_data.water_params.turbidity
        }
        
        
        features = {
            'ph': water_data['ph'],
            'hardness': water_data['hardness'],
            'solids': water_data['solids'],
            'chloramines': water_data['chloramines'],
            'sulfate': water_data['sulfate'],
            'conductivity': water_data['conductivity'],
            'organic_carbon': water_data['organic_carbon'],
            'trihalomethanes': water_data['trihalomethanes'],
            'turbidity': water_data['turbidity']
        }
        
        prediction, confidence = predict_water_quality(features)
        
 
        record_id = db.insert_water_quality_record(
            zone_id, water_data, prediction, confidence
        )
        
        if not record_id:
            raise HTTPException(status_code=500, detail="Failed to insert water quality record")
        
        return {
            "message": "Zone created successfully",
            "zone_id": zone_id,
            "zone_name": zone_data.zone_name,
            "record_id": record_id,
            "prediction": prediction,
            "confidence": round(confidence, 2),
            "is_potable": bool(prediction)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating zone: {str(e)}")

@app.post("/api/auth/login")
async def admin_login(auth: AdminAuth):
    """Admin login endpoint (returns token)"""
    if auth.email == ADMIN_EMAIL and auth.password == ADMIN_PASSWORD:
        return {
            "success": True,
            "token": ADMIN_PASSWORD,
            "message": "Login successful"
        }
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


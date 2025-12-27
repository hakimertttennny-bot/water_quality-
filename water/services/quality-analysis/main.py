"""
Quality Analysis Service - Microservice indépendant pour l'analyse de qualité d'eau
Effectue des analyses statistiques, détection d'anomalies, et rapports de qualité
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime, timedelta, date
import uvicorn
import pandas as pd
import numpy as np
import os
import requests
import logging
import json
import mysql.connector
from mysql.connector import Error
from statistics import mean, median, stdev

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Quality Analysis Service",
    description="Microservice d'analyse de qualité d'eau avec statistiques et détection d'anomalies",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gestionnaire d'exceptions global pour s'assurer que toutes les erreurs retournent du JSON
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Gestionnaire d'exceptions global pour retourner toujours du JSON"""
    logger.error(f"Erreur non gérée: {exc}", exc_info=True)
    if isinstance(exc, HTTPException):
        raise exc
    return JSONResponse(
        status_code=500,
        content={"detail": f"Erreur interne du serveur: {str(exc)}"}
    )

class WaterDataPoint(BaseModel):
    """Modèle pour un point de données de qualité d'eau"""
    ph: float
    Hardness: float
    Solids: float
    Chloramines: float
    Sulfate: float
    Conductivity: float
    Organic_carbon: float
    Trihalomethanes: float
    Turbidity: float

class AnalysisRequest(BaseModel):
    """Modèle pour demander une analyse"""
    zone_name: Optional[str] = Field(None, description="Nom de la zone à analyser")
    include_anomalies: bool = Field(True, description="Inclure la détection d'anomalies")

class StatisticalAnalysis(BaseModel):
    """Résultats d'analyse statistique"""
    parameter: str
    mean: float
    median: float
    std_dev: float
    min: float
    max: float
    q25: float
    q75: float
    optimal_range: Dict[str, float]
    within_range: float  # Pourcentage de valeurs dans la plage optimale

class AnomalyDetection(BaseModel):
    """Détection d'anomalies"""
    total_points: int
    anomalies_detected: int
    anomaly_rate: float
    anomalies: List[Dict]

class DailyQualityAverage(BaseModel):
    """Moyenne de qualité par jour"""
    date: str
    quality_score: float
    data_points_count: int
    category: Optional[str] = None

class ModelSummary(BaseModel):
    """Résumé des prédictions du modèle"""
    last_prediction: Optional[str]
    last_confidence: Optional[float]
    average_confidence: Optional[float]
    disagreement: bool = False

class ParameterStatus(BaseModel):
    """Statut par paramètre basé sur la valeur la plus récente"""
    parameter: str
    latest_value: Optional[float]
    status: str  # 'good', 'bad', 'missing'
    deviation: Optional[float] = None
    optimal_range: Optional[Dict[str, float]] = None
    timestamp: Optional[str] = None

class QualityAnalysisResponse(BaseModel):
    """Réponse avec l'analyse complète"""
    zone_name: Optional[str]
    data_period: Optional[str] = None  # Période réelle couverte par les données (si différente)
    total_data_points: int
    statistical_analysis: List[StatisticalAnalysis]
    parameter_statuses: List[ParameterStatus]
    anomaly_detection: Optional[AnomalyDetection]
    overall_quality_score: Optional[float] = None
    overall_quality_category: Optional[str] = None
    model_summary: Optional[ModelSummary] = None
    daily_averages: List[DailyQualityAverage]
    recommendations: List[str]
    partial: bool = False
    coverage_days: int = 0
    timestamp: str

# Configuration de la base de données
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "rootpassword")
DB_NAME = os.getenv("DB_NAME", "water_quality_db")

# Plages optimales pour chaque paramètre
OPTIMAL_RANGES = {
    "ph": {"min": 6.5, "max": 8.5},
    "Hardness": {"min": 47, "max": 323},
    "Solids": {"min": 320, "max": 61227},
    "Chloramines": {"min": 0.35, "max": 13},
    "Sulfate": {"min": 129, "max": 481},
    "Conductivity": {"min": 181, "max": 753},
    "Organic_carbon": {"min": 2.2, "max": 28.3},
    "Trihalomethanes": {"min": 0.7, "max": 124},
    "Turbidity": {"min": 1.45, "max": 6.74}
}

# Seuils de qualité (configurables via variables d'environnement)
QUALITY_EXCELLENT_THRESHOLD = float(os.getenv("QUALITY_EXCELLENT_THRESHOLD", 90.0))
QUALITY_GOOD_THRESHOLD = float(os.getenv("QUALITY_GOOD_THRESHOLD", 75.0))
QUALITY_FAIR_THRESHOLD = float(os.getenv("QUALITY_FAIR_THRESHOLD", 50.0))


def classify_quality(score: float) -> str:
    """Classifie la qualité globale selon un score (%) en catégories: excellent/good/fair/poor"""
    try:
        s = float(score)
    except Exception:
        return "unknown"
    if s >= QUALITY_EXCELLENT_THRESHOLD:
        return "excellent"
    if s >= QUALITY_GOOD_THRESHOLD:
        return "good"
    if s >= QUALITY_FAIR_THRESHOLD:
        return "fair"
    return "poor"

def safe_float(value):
    """Convertir une valeur en float valide pour JSON (remplace inf, -inf, NaN par 0.0)"""
    import math
    try:
        f_value = float(value)
        # Vérifier si la valeur est valide (pas inf, -inf, ou NaN)
        if math.isnan(f_value) or math.isinf(f_value):
            return 0.0
        return f_value
    except (ValueError, TypeError):
        return 0.0

def get_db_connection(retries=3, delay=2):
    """Créer une connexion à la base de données MySQL avec retry"""
    for attempt in range(retries):
        try:
            connection = mysql.connector.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                connection_timeout=5
            )
            return connection
        except Error as e:
            logger.warning(f"Tentative {attempt + 1}/{retries} - Erreur de connexion à la base de données: {e}")
            if attempt < retries - 1:
                import time
                time.sleep(delay)
            else:
                logger.error(f"Impossible de se connecter à la base de données après {retries} tentatives")
                return None
    return None

def detect_anomalies(df: pd.DataFrame) -> List[Dict]:
    """Détecter les anomalies dans les données"""
    anomalies = []
    
    for idx, row in df.iterrows():
        anomaly_flags = []
        
        for param, optimal in OPTIMAL_RANGES.items():
            # Ignorer les paramètres absents dans le DataFrame
            if param not in df.columns:
                continue

            # Récupérer la valeur en évitant les NaN ou valeurs invalides
            raw_value = row.get(param, None)
            if pd.isna(raw_value):
                continue
            try:
                value = float(raw_value)
            except (ValueError, TypeError):
                continue
                
            if value < optimal["min"] or value > optimal["max"]:
                # Convertir optimal["min"] et optimal["max"] en float pour la soustraction
                min_val = float(optimal["min"])
                max_val = float(optimal["max"])
                deviation = float(value - min_val) if value < min_val else float(value - max_val)
                
                anomaly_flags.append({
                    "parameter": param,
                    "value": safe_float(value),
                    "optimal_range": optimal,
                    "deviation": safe_float(deviation)
                })

        if anomaly_flags:
            anomalies.append({
                "index": int(idx),
                "timestamp": row.get("timestamp", "unknown"),
                "anomalies": anomaly_flags
            })
    
    return anomalies

def calculate_statistics(df: pd.DataFrame, param: str) -> StatisticalAnalysis:
    """Calculer les statistiques pour un paramètre"""
    # Gérer le cas où la colonne est absente
    if param not in df.columns:
        logger.warning(f"Paramètre '{param}' absent du DataFrame — renvoi de statistiques par défaut.")
        return StatisticalAnalysis(
            parameter=param,
            mean=0.0,
            median=0.0,
            std_dev=0.0,
            min=0.0,
            max=0.0,
            q25=0.0,
            q75=0.0,
            optimal_range=OPTIMAL_RANGES[param],
            within_range=0.0
        )
    # Convertir les valeurs en float pour éviter les problèmes de type avec decimal.Decimal
    values = df[param].dropna().astype(float)
    
    if len(values) == 0:
        return StatisticalAnalysis(
            parameter=param,
            mean=0.0,
            median=0.0,
            std_dev=0.0,
            min=0.0,
            max=0.0,
            q25=0.0,
            q75=0.0,
            optimal_range=OPTIMAL_RANGES[param],
            within_range=0.0
        )
    
    optimal = OPTIMAL_RANGES[param]
    min_val = float(optimal["min"])
    max_val = float(optimal["max"])
    within_range = ((values >= min_val) & (values <= max_val)).sum() / len(values) * 100
    
    # Calculer les statistiques avec gestion des cas spéciaux
    # std_dev peut être NaN si n=1, donc utiliser ddof=0 et remplacer NaN
    std_dev_value = values.std(ddof=0) if len(values) > 1 else 0.0
    
    return StatisticalAnalysis(
        parameter=param,
        mean=safe_float(values.mean()),
        median=safe_float(values.median()),
        std_dev=safe_float(std_dev_value),
        min=safe_float(values.min()),
        max=safe_float(values.max()),
        q25=safe_float(values.quantile(0.25)) if len(values) > 1 else safe_float(values.iloc[0]),
        q75=safe_float(values.quantile(0.75)) if len(values) > 1 else safe_float(values.iloc[0]),
        optimal_range=optimal,
        within_range=safe_float(within_range)
    )

def generate_recommendations(analysis: List[StatisticalAnalysis], anomalies: Optional[AnomalyDetection], model_summary: Optional[ModelSummary] = None, overall_category: Optional[str] = None, parameter_statuses: Optional[List[ParameterStatus]] = None, partial: bool = False) -> List[str]:
    """Générer des recommandations basées sur l'analyse, les paramètres récents et la prédiction du modèle

    Args:
        overall_category: catégorie globale calculée à partir du score (%)
        parameter_statuses: état le plus récent pour chaque paramètre
        partial: True si la couverture des données est insuffisante
    """
    recommendations = []

    # Indiquer si l'analyse est partielle (couverture faible)
    if partial:
        recommendations.append("Résultat partiel: données insuffisantes pour une période complète; vérifier la disponibilité des capteurs ou importer des données historiques.")

    # Recommandations basées sur le statut le plus récent des paramètres
    if parameter_statuses:
        for p in parameter_statuses:
            if p.status == 'bad':
                recommendations.append(
                    f"{p.parameter}: valeur récente {p.latest_value} hors plage optimale {p.optimal_range} (écart {p.deviation})."
                )
            elif p.status == 'missing':
                recommendations.append(f"{p.parameter}: aucune donnée récente disponible.")

    # Recommandations statistiques complémentaires
    for stat in analysis:
        if safe_float(stat.within_range) < 80:
            recommendations.append(
                f"Avertissement {stat.parameter}: Seulement {safe_float(stat.within_range):.1f}% des valeurs sont dans la plage optimale. Vérifier la source de contamination."
            )

        if safe_float(stat.mean) < stat.optimal_range["min"]:
            recommendations.append(
                f"{stat.parameter}: La valeur moyenne ({safe_float(stat.mean):.2f}) est en dessous de la plage optimale. Action corrective recommandée."
            )

        if safe_float(stat.mean) > stat.optimal_range["max"]:
            recommendations.append(
                f"{stat.parameter}: La valeur moyenne ({safe_float(stat.mean):.2f}) est au-dessus de la plage optimale. Action corrective recommandée."
            )

    if anomalies and anomalies.anomaly_rate > 10:
        recommendations.append(
            f"Taux d'anomalies élevé ({anomalies.anomaly_rate:.1f}%). Investigation urgente recommandée."
        )

    # Si aucune recommandation trouvée, se baser sur modèle ou catégorie globale
    if not recommendations:
        # Si le modèle signale un problème, privilégier l'alerte modèle
        if model_summary and model_summary.last_prediction == 'non_potable' and (safe_float(model_summary.last_confidence) or 0) >= float(os.getenv('MODEL_CONF_THRESHOLD', '50.0')):
            recommendations.append(f"Model prediction: non-potable (confidence {safe_float(model_summary.last_confidence):.1f}%). Investigation recommended.")
        elif overall_category is not None and overall_category == 'poor':
            recommendations.append("Qualité globale évaluée comme 'poor' selon les seuils configurés. Actions correctives recommandées.")
        else:
            recommendations.append("Aucun problème critique détecté sur les paramètres mesurés.")

    return recommendations

@app.get("/")
async def root():
    """Informations du service"""
    return {
        "service": "Quality Analysis Service",
        "version": "1.0.0",
        "description": "Service d'analyse de qualité d'eau avec statistiques et détection d'anomalies",
        "endpoints": {
            "health": "/health",
            "analyze": "/api/analyze",
            "analyze_zone": "/api/analyze/zone/{zone_name}",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Health check du service"""
    db_status = "connected"
    try:
        conn = get_db_connection(retries=1, delay=1)
        if conn:
            conn.close()
        else:
            db_status = "disconnected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    # Le service est healthy même si la DB n'est pas connectée (peut fonctionner en mode dégradé)
    return {
        "status": "healthy",
        "service": "quality-analysis",
        "database": db_status,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/analyze", response_model=QualityAnalysisResponse)
async def analyze_quality(request: AnalysisRequest):
    """
    Analyser la qualité de l'eau pour une zone donnée
    """
    try:
        conn = get_db_connection()
        if not conn:
            raise HTTPException(status_code=503, detail="Impossible de se connecter à la base de données")
        
        try:
            cursor = None
            try:
                cursor = conn.cursor(dictionary=True)

                # Récupérer les valeurs les plus récentes pour la zone demandée (aucune période fournie)
                if request.zone_name:
                    query = """
                        SELECT wqr.ph, wqr.hardness as Hardness, wqr.solids as Solids, 
                               wqr.chloramines as Chloramines, wqr.sulfate as Sulfate,
                               wqr.conductivity as Conductivity, wqr.organic_carbon as Organic_carbon, 
                               wqr.trihalomethanes as Trihalomethanes, wqr.turbidity as Turbidity,
                               z.zone_name, wqr.recorded_at as timestamp,
                               wqr.predicted_potability, wqr.prediction_confidence
                        FROM water_quality_records wqr
                        INNER JOIN zones z ON wqr.zone_id = z.zone_id
                        WHERE z.zone_name = %s
                        ORDER BY wqr.recorded_at DESC
                        LIMIT 1000
                    """
                    cursor.execute(query, (request.zone_name,))
                else:
                    query = """
                        SELECT wqr.ph, wqr.hardness as Hardness, wqr.solids as Solids, 
                               wqr.chloramines as Chloramines, wqr.sulfate as Sulfate,
                               wqr.conductivity as Conductivity, wqr.organic_carbon as Organic_carbon, 
                               wqr.trihalomethanes as Trihalomethanes, wqr.turbidity as Turbidity,
                               z.zone_name, wqr.recorded_at as timestamp,
                               wqr.predicted_potability, wqr.prediction_confidence
                        FROM water_quality_records wqr
                        INNER JOIN zones z ON wqr.zone_id = z.zone_id
                        ORDER BY wqr.recorded_at DESC
                        LIMIT 1000
                    """
                    cursor.execute(query)

                results = cursor.fetchall()

                # Si aucune donnée trouvée pour la période, essayer sans filtre de date
                if not results:
                    if request.zone_name:
                        query_fallback = """
                            SELECT wqr.ph, wqr.hardness as Hardness, wqr.solids as Solids, 
                                   wqr.chloramines as Chloramines, wqr.sulfate as Sulfate,
                                   wqr.conductivity as Conductivity, wqr.organic_carbon as Organic_carbon, 
                                   wqr.trihalomethanes as Trihalomethanes, wqr.turbidity as Turbidity,
                                   z.zone_name, wqr.recorded_at as timestamp
                            FROM water_quality_records wqr
                            INNER JOIN zones z ON wqr.zone_id = z.zone_id
                            WHERE z.zone_name = %s
                            ORDER BY wqr.recorded_at DESC
                            LIMIT 1000
                        """
                        cursor.execute(query_fallback, (request.zone_name,))
                    else:
                        query_fallback = """
                            SELECT wqr.ph, wqr.hardness as Hardness, wqr.solids as Solids, 
                                   wqr.chloramines as Chloramines, wqr.sulfate as Sulfate,
                                   wqr.conductivity as Conductivity, wqr.organic_carbon as Organic_carbon, 
                                   wqr.trihalomethanes as Trihalomethanes, wqr.turbidity as Turbidity,
                                   z.zone_name, wqr.recorded_at as timestamp
                            FROM water_quality_records wqr
                            INNER JOIN zones z ON wqr.zone_id = z.zone_id
                            ORDER BY wqr.recorded_at DESC
                            LIMIT 1000
                        """
                        cursor.execute(query_fallback)

                    results = cursor.fetchall()
            except Exception as e:
                logger.error(f"Erreur lors de l'exécution de la requête SQL: {e}")
                raise HTTPException(status_code=500, detail=f"Erreur lors de l'exécution de la requête SQL: {e}")
            finally:
                if cursor:
                    try:
                        cursor.close()
                    except Exception as e:
                        logger.warning(f"Erreur lors de la fermeture du curseur: {e}")
            
            if not results:
                raise HTTPException(status_code=404, detail="Aucune donnée trouvée dans la base de données")
            
            # Convertir en DataFrame
            df = pd.DataFrame(results)
            
            # Logger pour déboguer et vérifier que les données viennent bien de la base de données
            logger.info(f"=== Données récupérées de la base de données ===")
            logger.info(f"Nombre de lignes récupérées: {len(df)}")
            if len(df) > 0:
                logger.info(f"Colonnes disponibles: {list(df.columns)}")
                first_row = df.iloc[0].to_dict()
                logger.info(f"Première ligne (valeurs brutes de la DB): {first_row}")
                
                # Vérifier que les valeurs ne sont pas toutes identiques (signe de données simulées)
                if 'ph' in df.columns:
                    unique_ph = df['ph'].nunique()
                    logger.info(f"Nombre de valeurs pH uniques: {unique_ph} sur {len(df)} lignes")
                    if unique_ph == 1:
                        logger.warning("Toutes les valeurs de pH sont identiques. Vérifiez que les données viennent bien de la base de données.")
            
            # Convertir toutes les colonnes numériques de decimal.Decimal en float
            numeric_columns = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                             'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity', 'prediction_confidence']
            for col in numeric_columns:
                if col in df.columns:
                    df[col] = df[col].astype(float)
                else:
                    logger.warning(f"Colonne {col} non trouvée dans le DataFrame")

            # Traiter predicted_potability séparément (0/1)
            if 'predicted_potability' in df.columns:
                try:
                    df['predicted_potability'] = df['predicted_potability'].astype(int)
                except Exception:
                    logger.debug("Impossible de convertir 'predicted_potability' en int")
            
            # Déterminer la période réelle des données récupérées et le niveau de couverture
            data_period_str = None
            coverage_days = 0
            partial = False

            if 'timestamp' in df.columns and len(df) > 0:
                # Convertir la colonne timestamp en datetime si elle est une string
                if df['timestamp'].dtype == 'object':
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                actual_start = df['timestamp'].min()
                actual_end = df['timestamp'].max()
                data_period_str = f"{actual_start.date()} to {actual_end.date()}"
                # Coverage in days (inclusive)
                data_days = (actual_end.date() - actual_start.date()).days + 1
                coverage_days = int(data_days)
                # Alerter si une seule journée ou couverture faible
                if coverage_days <= 1:
                    logger.warning(f"Les données récupérées couvrent une seule journée: {data_period_str}")
                    partial = True
            else:
                data_period_str = None
                coverage_days = 0
                partial = True
            
            # Calculer les statistiques pour chaque paramètre
            statistical_analysis = []
            for param in OPTIMAL_RANGES.keys():
                if param not in df.columns:
                    logger.warning(f"Paramètre '{param}' absent des données — statistiques par défaut (0).")
                    statistical_analysis.append(StatisticalAnalysis(
                        parameter=param,
                        mean=0.0,
                        median=0.0,
                        std_dev=0.0,
                        min=0.0,
                        max=0.0,
                        q25=0.0,
                        q75=0.0,
                        optimal_range=OPTIMAL_RANGES[param],
                        within_range=0.0
                    ))
                    continue
                stat = calculate_statistics(df, param)
                statistical_analysis.append(stat) 
            
            # Statut par paramètre (lecture la plus récente)
            parameter_statuses = []
            try:
                if 'timestamp' in df.columns and len(df) > 0:
                    latest_row = df.sort_values('timestamp', ascending=False).iloc[0]
                elif len(df) > 0:
                    latest_row = df.iloc[0]
                else:
                    latest_row = None
            except Exception:
                latest_row = None

            for param, optimal in OPTIMAL_RANGES.items():
                if latest_row is None or param not in df.columns or pd.isna(latest_row.get(param)):
                    parameter_statuses.append(ParameterStatus(
                        parameter=param,
                        latest_value=None,
                        status='missing',
                        deviation=None,
                        optimal_range=optimal,
                        timestamp=None
                    ))
                    continue
                value = safe_float(latest_row.get(param))
                min_val = float(optimal['min'])
                max_val = float(optimal['max'])
                if min_val <= value <= max_val:
                    status = 'good'
                    deviation = 0.0
                else:
                    status = 'bad'
                    deviation = safe_float(value - (min_val if value < min_val else max_val))
                parameter_statuses.append(ParameterStatus(
                    parameter=param,
                    latest_value=value,
                    status=status,
                    deviation=deviation,
                    optimal_range=optimal,
                    timestamp=str(latest_row.get('timestamp')) if 'timestamp' in latest_row else None
                ))

            # Détection d'anomalies
            anomaly_detection = None
            if request.include_anomalies:
                anomalies = detect_anomalies(df)
                anomaly_rate = safe_float((len(anomalies) / len(df) * 100) if len(df) > 0 else 0.0)
                anomaly_detection = AnomalyDetection(
                    total_points=len(df),
                    anomalies_detected=len(anomalies),
                    anomaly_rate=anomaly_rate,
                    anomalies=anomalies[:50]  # Limiter à 50 anomalies pour la réponse
                )
            
            # Calculer le score global de qualité basé sur les données réelles de la base
            # Utiliser la moyenne des pourcentages de paramètres dans la plage optimale
            avg_within_range = mean([stat.within_range for stat in statistical_analysis])
            overall_quality_score = safe_float(avg_within_range)
            
            # Ajuster le score en fonction des anomalies détectées
            if anomaly_detection:
                anomaly_rate = safe_float(anomaly_detection.anomaly_rate)
                overall_quality_score = safe_float(overall_quality_score * (1 - anomaly_rate / 100))

            # Résumé et ajustement basé sur la prédiction du modèle (utiliser le service de prédiction si nécessaire)
            model_summary = None
            PREDICTION_SERVICE_URL = os.getenv('PREDICTION_SERVICE_URL', 'http://prediction-service:8002/api/predict')
            MODEL_CONF_THRESHOLD = float(os.getenv('MODEL_CONF_THRESHOLD', '50.0'))

            try:
                # Choisir la ligne la plus récente comme entrée pour la prédiction live
                if 'timestamp' in df.columns:
                    latest = df.sort_values('timestamp', ascending=False).iloc[0]
                else:
                    latest = df.iloc[0]

                # Préparer features pour la prédiction
                features = {
                    'ph': latest.get('ph'),
                    'hardness': latest.get('Hardness'),
                    'solids': latest.get('Solids'),
                    'chloramines': latest.get('Chloramines'),
                    'sulfate': latest.get('Sulfate'),
                    'conductivity': latest.get('Conductivity'),
                    'organic_carbon': latest.get('Organic_carbon'),
                    'trihalomethanes': latest.get('Trihalomethanes'),
                    'turbidity': latest.get('Turbidity')
                }

                # Si la DB contient déjà prediction/confidence utilisable, on l'utilise comme point de départ
                last_pred = latest.get('predicted_potability', None) if 'predicted_potability' in df.columns else None
                last_conf = latest.get('prediction_confidence', None) if 'prediction_confidence' in df.columns else None

                # Si une valeur de prédiction depuis DB est manquante ou None, appeler le service de prédiction
                if last_pred in (None, '') or last_conf in (None, ''):
                    try:
                        resp = requests.post(PREDICTION_SERVICE_URL, json={
                            'ph': features['ph'],
                            'hardness': features['hardness'],
                            'solids': features['solids'],
                            'chloramines': features['chloramines'],
                            'sulfate': features['sulfate'],
                            'conductivity': features['conductivity'],
                            'organic_carbon': features['organic_carbon'],
                            'trihalomethanes': features['trihalomethanes'],
                            'turbidity': features['turbidity']
                        }, timeout=5)
                        if resp.status_code == 200:
                            pj = resp.json()
                            last_pred = int(pj.get('prediction'))
                            last_conf = float(pj.get('confidence'))
                    except Exception as e:
                        logger.debug(f"Prediction service call failed: {e}")

                # Calculer moyenne des confidences si présentes
                avg_conf = None
                if 'prediction_confidence' in df.columns and df['prediction_confidence'].dropna().shape[0] > 0:
                    avg_conf = safe_float(df['prediction_confidence'].dropna().astype(float).mean())

                pred_str = None
                if last_pred is not None:
                    pred_str = 'potable' if int(last_pred) == 1 else 'non_potable'

                disagreement = False
                # Ajustement : si le modèle (live ou DB) prédit non-potable avec confiance >= threshold, réduire fortement le score
                if pred_str == 'non_potable' and last_conf is not None:
                    try:
                        last_conf_val = float(last_conf)
                    except Exception:
                        last_conf_val = 0.0

                    if last_conf_val >= MODEL_CONF_THRESHOLD:
                        # Réduire fortement le score proportionnellement à la confiance du modèle
                        overall_quality_score = safe_float(min(overall_quality_score, overall_quality_score * (1 - last_conf_val / 100)))
                        disagreement = True

                model_summary = ModelSummary(
                    last_prediction=pred_str,
                    last_confidence=safe_float(last_conf) if last_conf is not None else None,
                    average_confidence=avg_conf,
                    disagreement=disagreement
                )
            except Exception as e:
                logger.debug(f"Erreur lors du calcul du résumé du modèle: {e}")
                model_summary = None
            # Logger pour vérifier que le score est réaliste
            logger.info(f"=== Calcul du score global de qualité ===")
            logger.info(f"Moyenne des paramètres dans la plage optimale: {safe_float(avg_within_range):.2f}%")
            if anomaly_detection:
                logger.info(f"Taux d'anomalies: {safe_float(anomaly_detection.anomaly_rate):.2f}%")
            logger.info(f"Score global final: {safe_float(overall_quality_score):.2f}%")
            
            # Avertir si le score semble irréaliste (trop élevé sans anomalies)
            if safe_float(overall_quality_score) >= 99.0 and (not anomaly_detection or safe_float(anomaly_detection.anomaly_rate) < 1.0):
                logger.warning(f"Score de qualité très élevé ({safe_float(overall_quality_score):.2f}%). Vérifiez les données de la base de données.")
            # Calculer la moyenne de qualité par jour
            daily_averages = []
            if 'timestamp' in df.columns and len(df) > 0:
                # S'assurer que timestamp est en datetime
                if df['timestamp'].dtype == 'object':
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                
                # Créer une colonne pour la date (sans l'heure)
                df['date'] = df['timestamp'].dt.date
                
                # Calculer le score de qualité pour chaque ligne
                # Score basé sur le pourcentage de paramètres dans la plage optimale
                def calculate_row_quality_score(row):
                    """Calculer le score de qualité pour une ligne basé sur les données réelles de la base"""
                    score = 0.0
                    count = 0
                    # Mapping des noms de colonnes de la base de données vers les clés OPTIMAL_RANGES
                    param_mapping = {
                        'ph': 'ph',
                        'Hardness': 'Hardness',
                        'Solids': 'Solids',
                        'Chloramines': 'Chloramines',
                        'Sulfate': 'Sulfate',
                        'Conductivity': 'Conductivity',
                        'Organic_carbon': 'Organic_carbon',
                        'Trihalomethanes': 'Trihalomethanes',
                        'Turbidity': 'Turbidity'
                    }
                    
                    for db_col, param_key in param_mapping.items():
                        # Vérifier si la colonne existe dans la ligne
                        if db_col in row and pd.notna(row[db_col]):
                            try:
                                value = float(row[db_col])
                                if param_key in OPTIMAL_RANGES:
                                    optimal = OPTIMAL_RANGES[param_key]
                                    min_val = float(optimal["min"])
                                    max_val = float(optimal["max"])
                                    # Vérifier si la valeur est dans la plage optimale
                                    if min_val <= value <= max_val:
                                        score += 1.0
                                    # Toujours compter le paramètre, même s'il est hors plage
                                    count += 1
                            except (ValueError, TypeError) as e:
                                # Ignorer les valeurs non numériques
                                logger.debug(f"Erreur de conversion pour {db_col}: {e}")
                                continue
                    
                    # Calculer le pourcentage de paramètres dans la plage optimale
                    quality_percentage = (score / count * 100) if count > 0 else 0.0
                    return safe_float(quality_percentage)
                
                # Vérifier que les colonnes nécessaires existent avant de calculer le score
                required_cols = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                               'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
                missing_cols = [col for col in required_cols if col not in df.columns]
                if missing_cols:
                    logger.error(f"Colonnes manquantes dans le DataFrame: {missing_cols}")
                    logger.error(f"Colonnes disponibles: {list(df.columns)}")
                    # Si des colonnes manquent, créer un score par défaut de 0
                    df['quality_score'] = 0.0
                    logger.warning("Impossible de calculer le score de qualité - colonnes manquantes")
                else:
                    df['quality_score'] = df.apply(calculate_row_quality_score, axis=1)
                    
                    # Logger pour vérifier les scores calculés avec les vraies valeurs de la base
                    if len(df) > 0:
                        sample_row = df.iloc[0]
                        logger.info(f"=== Vérification des données de la base de données ===")
                        logger.info(f"Exemple de données réelles de la ligne: ph={sample_row.get('ph', 'N/A')}, Hardness={sample_row.get('Hardness', 'N/A')}, Solids={sample_row.get('Solids', 'N/A')}")
                        logger.info(f"Chloramines={sample_row.get('Chloramines', 'N/A')}, Sulfate={sample_row.get('Sulfate', 'N/A')}, Conductivity={sample_row.get('Conductivity', 'N/A')}")
                        logger.info(f"Organic_carbon={sample_row.get('Organic_carbon', 'N/A')}, Trihalomethanes={sample_row.get('Trihalomethanes', 'N/A')}, Turbidity={sample_row.get('Turbidity', 'N/A')}")
                        logger.info(f"Score de qualité calculé pour cette ligne: {safe_float(df['quality_score'].iloc[0]):.2f}%")
                        logger.info(f"Scores de qualité - Min: {safe_float(df['quality_score'].min()):.2f}%, Max: {safe_float(df['quality_score'].max()):.2f}%, Moyenne: {safe_float(df['quality_score'].mean()):.2f}%")
                        
                        # Vérifier quelques valeurs pour s'assurer qu'elles sont réalistes
                        if safe_float(df['quality_score'].mean()) >= 99.0:
                            logger.warning("Score de qualité moyen très élevé (>=99%). Vérifiez que les données viennent bien de la base de données.")
                            # Logger quelques valeurs brutes pour vérification
                            for idx in range(min(3, len(df))):
                                row = df.iloc[idx]
                                logger.info(f"Ligne {idx}: ph={row.get('ph')}, Hardness={row.get('Hardness')}, Score={safe_float(df['quality_score'].iloc[idx]):.2f}%")
                
                # Grouper par date et calculer la moyenne
                daily_stats = df.groupby('date').agg({
                    'quality_score': 'mean',
                    'date': 'count'
                }).rename(columns={'date': 'count'}).reset_index()
                
                # Logger pour vérifier les moyennes quotidiennes
                logger.info(f"Nombre de jours avec données: {len(daily_stats)}")
                if len(daily_stats) > 0:
                    logger.info(f"Première moyenne quotidienne: Date={daily_stats.iloc[0]['date']}, Score={safe_float(daily_stats.iloc[0]['quality_score']):.2f}%, Count={daily_stats.iloc[0]['count']}")
                
                # Convertir en liste de DailyQualityAverage (avec catégorie basée sur score journalier)
                for _, row in daily_stats.iterrows():
                    q_score = safe_float(row['quality_score'])
                    daily_averages.append(DailyQualityAverage(
                        date=str(row['date']),
                        quality_score=q_score,
                        data_points_count=int(row['count']),
                        category=classify_quality(q_score)
                    ))
                
                # Trier par date (du plus ancien au plus récent)
                daily_averages.sort(key=lambda x: x.date)

            # Déterminer la catégorie globale de qualité (sauf si partiel)
            if partial:
                overall_quality_score_return = None
                overall_quality_category = None
            else:
                overall_quality_score_return = safe_float(overall_quality_score)
                overall_quality_category = classify_quality(overall_quality_score)

            # Générer les recommandations (prioriser les statuts par paramètre)
            recommendations = generate_recommendations(statistical_analysis, anomaly_detection, model_summary, overall_quality_category, parameter_statuses, partial)

            return QualityAnalysisResponse(
                zone_name=request.zone_name,
                data_period=data_period_str,
                total_data_points=len(df),
                statistical_analysis=statistical_analysis,
                parameter_statuses=parameter_statuses,
                anomaly_detection=anomaly_detection,
                overall_quality_score=overall_quality_score_return,
                overall_quality_category=overall_quality_category,
                model_summary=model_summary,
                daily_averages=daily_averages,
                recommendations=recommendations,
                partial=partial,
                coverage_days=coverage_days,
                timestamp=datetime.now().isoformat()
            )
        
        finally:
            if conn:
                try:
                    conn.close()
                except Exception as e:
                    logger.warning(f"Erreur lors de la fermeture de la connexion DB: {e}")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de l'analyse: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Erreur lors de l'analyse: {str(e)}")

@app.get("/api/analyze/zone/{zone_name}")
async def analyze_zone(
    zone_name: str,
    days: int = 7,
    include_anomalies: bool = True,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
):
    """Analyser la qualité pour une zone spécifique"""
    request = AnalysisRequest(
        zone_name=zone_name,
        days=days,
        include_anomalies=include_anomalies,
        start_date=start_date,
        end_date=end_date
    )
    return await analyze_quality(request)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8008))
    
    print("=" * 50)
    print("Quality Analysis Service")
    print("=" * 50)
    print(f"Port: {port}")
    print(f"Documentation: http://localhost:{port}/docs")
    
    # Attendre que MySQL soit disponible au démarrage
    print("Attente de la connexion à MySQL...")
    import time
    max_retries = 10
    for i in range(max_retries):
        conn = get_db_connection(retries=1, delay=1)
        if conn:
            conn.close()
            print("✅ Connexion à MySQL établie")
            break
        else:
            if i < max_retries - 1:
                print(f"⏳ Tentative {i+1}/{max_retries} - Réessai dans 2 secondes...")
                time.sleep(2)
            else:
                print("⚠️ MySQL non disponible, le service démarre quand même (mode dégradé)")
    
    print("=" * 50)
    
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")


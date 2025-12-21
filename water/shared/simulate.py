"""
Module de simulation de qualité d'eau - Similaire à WaterSense-main
Génère des valeurs aléatoires et utilise le modèle ML pour prédire la qualité
"""
import pandas as pd
import numpy as np
import random
from datetime import datetime
import os
import joblib


def generate_single_water_sample(include_anomaly=False):
    """
    Génère UNE seule valeur aléatoire de qualité d'eau (comme WaterSense-main data_acquisition)
    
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
    
    return data


def load_model_components(models_dir='models'):
    """
    Charge les composants du modèle (modèle, scaler, imputer, etc.)
    
    Args:
        models_dir: Chemin vers le dossier contenant les modèles
    
    Returns:
        Tuple (model, scaler, imputer, feature_selector, selected_features, is_optimized)
    """
    try:
        model_path = os.path.join(models_dir, 'water_quality_model.pkl')
        scaler_path = os.path.join(models_dir, 'scaler.pkl')
        imputer_path = os.path.join(models_dir, 'imputer.pkl')
        metadata_path = os.path.join(models_dir, 'model_metadata.pkl')
        
        if not all(os.path.exists(p) for p in [model_path, scaler_path, imputer_path]):
            return None, None, None, None, None, False
        
        model = joblib.load(model_path)
        scaler = joblib.load(scaler_path)
        imputer = joblib.load(imputer_path)
        
        feature_selector = None
        selected_features = None
        is_optimized = False
        
        # Essayer de charger les métadonnées pour le modèle optimisé
        if os.path.exists(metadata_path):
            try:
                metadata = joblib.load(metadata_path)
                feature_selector = metadata.get('feature_selector')
                selected_features = metadata.get('selected_features')
                is_optimized = metadata.get('is_optimized', False)
            except:
                pass
        
        # Essayer de charger les fichiers individuels si les métadonnées ne sont pas disponibles
        if not is_optimized:
            feature_selector_path = os.path.join(models_dir, 'feature_selector.pkl')
            selected_features_path = os.path.join(models_dir, 'selected_features.pkl')
            
            if os.path.exists(feature_selector_path):
                feature_selector = joblib.load(feature_selector_path)
            if os.path.exists(selected_features_path):
                selected_features = joblib.load(selected_features_path)
                is_optimized = True
        
        return model, scaler, imputer, feature_selector, selected_features, is_optimized
    
    except Exception as e:
        print(f"Erreur lors du chargement du modèle: {e}")
        return None, None, None, None, None, False


def predict_water_quality_single(data, model, scaler, imputer, feature_selector=None, selected_features=None, is_optimized=False):
    """
    Prédit la qualité de l'eau pour UNE seule donnée (comme WaterSense-main quality_analyzer mais avec ML)
    
    Args:
        data: Dict avec les features (ph, Hardness, Solids, etc.)
        model: Modèle entraîné
        scaler: Scaler pour normaliser les données
        imputer: Imputer pour gérer les valeurs manquantes
        feature_selector: Sélecteur de features (optionnel)
        selected_features: Liste des features sélectionnées (optionnel)
        is_optimized: Indique si le modèle est optimisé
    
    Returns:
        Dict avec prediction, confidence, status, message (comme AnalysisResult de WaterSense-main)
    """
    feature_names = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                     'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
    
    # Préparer les données
    df = pd.DataFrame([{
        'ph': data.get('ph', 7.0),
        'Hardness': data.get('Hardness', 200.0),
        'Solids': data.get('Solids', 20000.0),
        'Chloramines': data.get('Chloramines', 7.0),
        'Sulfate': data.get('Sulfate', 300.0),
        'Conductivity': data.get('Conductivity', 400.0),
        'Organic_carbon': data.get('Organic_carbon', 12.0),
        'Trihalomethanes': data.get('Trihalomethanes', 60.0),
        'Turbidity': data.get('Turbidity', 4.0)
    }], columns=feature_names)
    
    # Imputation
    df_imputed = pd.DataFrame(imputer.transform(df), columns=feature_names)
    
    # Feature selection si optimisé
    if is_optimized and feature_selector is not None and selected_features is not None:
        try:
            df_selected_array = feature_selector.transform(df_imputed)
            df_selected = pd.DataFrame(df_selected_array, columns=selected_features)
            df_scaled = scaler.transform(df_selected)
        except:
            df_scaled = scaler.transform(df_imputed)
    else:
        df_scaled = scaler.transform(df_imputed)
    
    # Prédiction
    prediction = int(model.predict(df_scaled)[0])
    probabilities = model.predict_proba(df_scaled)[0]
    confidence = round(float(max(probabilities) * 100), 2)
    
    # Déterminer le status (comme WaterSense-main: Normal, Avertissement, Critique)
    if prediction == 1:
        if confidence >= 80:
            status = "Normal"
            message = "La qualité de l'eau est dans les normes. Eau potable."
        elif confidence >= 70:
            status = "Avertissement"
            message = f"Eau potable mais avec une confiance modérée ({confidence}%). Vérification recommandée."
        else:
            status = "Avertissement"
            message = f"Eau potable mais avec une confiance faible ({confidence}%). Analyse approfondie recommandée."
    else:
        # Eau non potable
        issues = []
        
        # Analyser les paramètres critiques
        if data.get('ph', 7.0) < 6.0 or data.get('ph', 7.0) > 8.5:
            issues.append(f"pH {data.get('ph', 7.0):.2f} hors normes (6.5-8.5)")
        
        if data.get('Turbidity', 4.0) > 5.0:
            issues.append(f"Turbidité {data.get('Turbidity', 4.0):.2f} NTU > 5.0")
        
        if data.get('Solids', 20000.0) > 30000.0:
            issues.append(f"Solides dissous {data.get('Solids', 20000.0):.0f} trop élevés")
        
        if data.get('Organic_carbon', 12.0) > 15.0:
            issues.append(f"Carbone organique {data.get('Organic_carbon', 12.0):.2f} trop élevé")
        
        if confidence >= 80:
            status = "Critique"
            message = f"Eau NON POTABLE détectée (Confiance: {confidence}%). " + (" | ".join(issues) if issues else "Paramètres critiques détectés.")
        elif confidence >= 70:
            status = "Critique"
            message = f"Eau NON POTABLE détectée (Confiance: {confidence}%). " + (" | ".join(issues) if issues else "Paramètres problématiques détectés.")
        else:
            status = "Avertissement"
            message = f"Eau potentiellement non potable (Confiance: {confidence}%). " + (" | ".join(issues) if issues else "Analyse approfondie requise.")
    
    return {
        'prediction': prediction,
        'confidence': confidence,
        'status': status,
        'message': message,
        'is_potable': bool(prediction),
        'quality_status': 'Potable' if prediction == 1 else 'Non Potable'
    }


def simulate_and_analyze(models_dir='models', include_anomaly=False):
    """
    Simule une valeur et l'analyse (comme WaterSense-main: simulate + analyze)
    
    Args:
        models_dir: Chemin vers le dossier des modèles
        include_anomaly: Forcer une anomalie
    
    Returns:
        Tuple (data, analysis_result)
    """
    # 1. Générer les données (comme /simulate de data_acquisition)
    data = generate_single_water_sample(include_anomaly=include_anomaly)
    
    # 2. Charger le modèle
    model, scaler, imputer, feature_selector, selected_features, is_optimized = load_model_components(models_dir)
    
    if model is None or scaler is None or imputer is None:
        return data, {
            'prediction': None,
            'confidence': None,
            'status': 'Erreur',
            'message': 'Modèle non disponible',
            'is_potable': None,
            'quality_status': 'Inconnu'
        }
    
    # 3. Analyser avec le modèle (comme /analyze de quality_analyzer)
    analysis = predict_water_quality_single(
        data, model, scaler, imputer,
        feature_selector, selected_features, is_optimized
    )
    
    return data, analysis


# Stockage en mémoire pour garder l'historique (comme WaterSense-main)
data_store = []


def get_data_store(limit=100):
    """
    Récupère l'historique des données simulées
    
    Args:
        limit: Nombre maximum de données à retourner
    
    Returns:
        Liste des données
    """
    return data_store[-limit:] if len(data_store) > limit else data_store


def add_to_store(data, analysis):
    """
    Ajoute une donnée et son analyse au store
    
    Args:
        data: Données générées
        analysis: Résultat de l'analyse
    """
    combined = {**data, **analysis}
    data_store.append(combined)
    # Garder seulement les 100 dernières (comme WaterSense-main)
    if len(data_store) > 100:
        data_store.pop(0)

"""
Script pour peupler la base de données avec des exemples de données de qualité d'eau
pour différentes zones de Tetouan
"""
import pandas as pd
import numpy as np
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.database import WaterQualityDB
import joblib
import os

def populate_database():
    """Peupler la base de données avec des exemples de données"""
    print("=" * 60)
    print("Peuplement de la base de données avec des exemples")
    print("=" * 60)
    
    db = WaterQualityDB()
    
    if not db.connect():
        print("❌ Impossible de se connecter à la base de données")
        return False
    
    # Créer les tables si elles n'existent pas
    db.create_tables()
    
    # Zones de Tetouan avec des données réalistes
    zones_data = {
        "Downtown Tetouan": {
            'ph': 7.2,
            'hardness': 180.0,
            'solids': 19500.0,
            'chloramines': 6.8,
            'sulfate': 320.0,
            'conductivity': 420.0,
            'organic_carbon': 11.5,
            'trihalomethanes': 65.0,
            'turbidity': 3.8
        },
        "Martil": {
            'ph': 7.5,
            'hardness': 220.0,
            'solids': 21000.0,
            'chloramines': 7.2,
            'sulfate': 350.0,
            'conductivity': 480.0,
            'organic_carbon': 12.8,
            'trihalomethanes': 72.0,
            'turbidity': 4.2
        },
        "M'diq": {
            'ph': 7.0,
            'hardness': 195.0,
            'solids': 18800.0,
            'chloramines': 6.5,
            'sulfate': 310.0,
            'conductivity': 400.0,
            'organic_carbon': 10.9,
            'trihalomethanes': 58.0,
            'turbidity': 3.5
        },
        "Fnideq": {
            'ph': 7.3,
            'hardness': 205.0,
            'solids': 20000.0,
            'chloramines': 7.0,
            'sulfate': 330.0,
            'conductivity': 450.0,
            'organic_carbon': 12.0,
            'trihalomethanes': 68.0,
            'turbidity': 4.0
        },
        "Tetouan Center": {
            'ph': 7.1,
            'hardness': 175.0,
            'solids': 18500.0,
            'chloramines': 6.3,
            'sulfate': 300.0,
            'conductivity': 390.0,
            'organic_carbon': 10.5,
            'trihalomethanes': 55.0,
            'turbidity': 3.2
        },
        "Tetouan North": {
            'ph': 6.8,
            'hardness': 240.0,
            'solids': 22500.0,
            'chloramines': 7.5,
            'sulfate': 380.0,
            'conductivity': 520.0,
            'organic_carbon': 14.2,
            'trihalomethanes': 78.0,
            'turbidity': 4.8
        },
        "Tetouan South": {
            'ph': 7.4,
            'hardness': 190.0,
            'solids': 19200.0,
            'chloramines': 6.9,
            'sulfate': 315.0,
            'conductivity': 410.0,
            'organic_carbon': 11.2,
            'trihalomethanes': 62.0,
            'turbidity': 3.6
        }
    }
    
    print("\n📝 Ajout des zones et données...")
    
    for zone_name, water_values in zones_data.items():
        # Vérifier si la zone existe
        zone_id = db.get_zone_id(zone_name)
        
        if not zone_id:
            # Créer la zone
            zone_id = db.add_zone(zone_name, 'Tetouan')
            print(f"  ✅ Zone créée: {zone_name}")
        else:
            print(f"  ℹ️  Zone existante: {zone_name}")
        
        if zone_id:
            # Vérifier si des données existent déjà pour cette zone
            existing_data = db.get_latest_zone_water_data(zone_id)
            
            if not existing_data:
                # Charger le modèle pour faire une vraie prédiction
                try:
                    model = joblib.load('models/water_quality_model.pkl')
                    scaler = joblib.load('models/scaler.pkl')
                    imputer = joblib.load('models/imputer.pkl')
                    
                    # Préparer les features
                    features = {
                        'ph': water_values['ph'],
                        'Hardness': water_values['hardness'],
                        'Solids': water_values['solids'],
                        'Chloramines': water_values['chloramines'],
                        'Sulfate': water_values['sulfate'],
                        'Conductivity': water_values['conductivity'],
                        'Organic_carbon': water_values['organic_carbon'],
                        'Trihalomethanes': water_values['trihalomethanes'],
                        'Turbidity': water_values['turbidity']
                    }
                    
                    # Faire la prédiction
                    feature_names = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                                   'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
                    df = pd.DataFrame([features], columns=feature_names)
                    df_imputed = pd.DataFrame(imputer.transform(df), columns=feature_names)
                    df_scaled = scaler.transform(df_imputed)
                    
                    prediction = int(model.predict(df_scaled)[0])
                    probabilities = model.predict_proba(df_scaled)[0]
                    confidence = float(max(probabilities) * 100)
                    
                except FileNotFoundError:
                    print(f"    ⚠️  Modèle non trouvé, utilisation d'une estimation simple")
                    # Estimation simple si le modèle n'est pas disponible
                    if 6.5 <= water_values['ph'] <= 8.5 and water_values['turbidity'] < 5:
                        prediction = 1
                        confidence = 85.0
                    else:
                        prediction = 0
                        confidence = 75.0
                
                # Insérer les données (convertir en types Python natifs)
                water_data = {
                    'ph': float(water_values['ph']),
                    'hardness': float(water_values['hardness']),
                    'solids': float(water_values['solids']),
                    'chloramines': float(water_values['chloramines']),
                    'sulfate': float(water_values['sulfate']),
                    'conductivity': float(water_values['conductivity']),
                    'organic_carbon': float(water_values['organic_carbon']),
                    'trihalomethanes': float(water_values['trihalomethanes']),
                    'turbidity': float(water_values['turbidity'])
                }
                
                record_id = db.insert_water_quality_record(
                    zone_id, water_data, prediction, confidence
                )
                
                if record_id:
                    status = "✅ Potable" if prediction == 1 else "❌ Non Potable"
                    print(f"    → Données ajoutées: {status} (Confiance: {confidence:.1f}%)")
                else:
                    print(f"    ❌ Erreur lors de l'ajout des données")
            else:
                print(f"    ℹ️  Données déjà présentes pour cette zone")
    
    print("\n✅ Peuplement terminé!")
    db.disconnect()
    return True

if __name__ == "__main__":
    populate_database()


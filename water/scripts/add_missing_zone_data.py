"""
Script pour ajouter des données de qualité d'eau manquantes pour les zones
qui existent mais n'ont pas encore de données
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.database import WaterQualityDB
import joblib
import pandas as pd
import os

def add_missing_data():
    """Ajouter des données pour les zones qui n'en ont pas"""
    print("=" * 60)
    print("Ajout de données manquantes pour les zones")
    print("=" * 60)
    
    db = WaterQualityDB()
    
    if not db.connect():
        print("❌ Impossible de se connecter à la base de données")
        return False
    
    # Récupérer toutes les zones
    zones_df = db.get_all_zones()
    
    if zones_df.empty:
        print("ℹ️  Aucune zone trouvée dans la base de données")
        return False
    
    print(f"\n📋 {len(zones_df)} zone(s) trouvée(s)\n")
    
    # Données par défaut pour les zones sans données spécifiques
    default_water_data = {
        'ph': 7.2,
        'hardness': 200.0,
        'solids': 20000.0,
        'chloramines': 7.0,
        'sulfate': 330.0,
        'conductivity': 450.0,
        'organic_carbon': 12.0,
        'trihalomethanes': 68.0,
        'turbidity': 4.0
    }
    
    # Données spécifiques pour certaines zones connues
    zone_specific_data = {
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
        }
    }
    
    zones_added = 0
    zones_skipped = 0
    
    for _, row in zones_df.iterrows():
        zone_id = row['zone_id']
        zone_name = row['zone_name']
        
        # Vérifier si des données existent déjà
        existing_data = db.get_latest_zone_water_data(zone_id)
        
        if existing_data:
            print(f"  ✓ {zone_name}: Données déjà présentes")
            zones_skipped += 1
            continue
        
        # Utiliser les données spécifiques si disponibles, sinon les données par défaut
        water_values = zone_specific_data.get(zone_name, default_water_data)
        
        print(f"\n  📝 Ajout de données pour: {zone_name}")
        
        # Préparer les features pour la prédiction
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
        
        # Faire la prédiction si le modèle est disponible
        try:
            model_path = 'models/water_quality_model.pkl'
            scaler_path = 'models/scaler.pkl'
            imputer_path = 'models/imputer.pkl'
            
            if os.path.exists(model_path) and os.path.exists(scaler_path) and os.path.exists(imputer_path):
                model = joblib.load(model_path)
                scaler = joblib.load(scaler_path)
                imputer = joblib.load(imputer_path)
                
                # Préparer les données
                feature_names = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                               'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
                df = pd.DataFrame([features], columns=feature_names)
                df_imputed = pd.DataFrame(imputer.transform(df), columns=feature_names)
                df_scaled = scaler.transform(df_imputed)
                
                prediction = int(model.predict(df_scaled)[0])
                probabilities = model.predict_proba(df_scaled)[0]
                confidence = float(max(probabilities) * 100)
            else:
                # Estimation simple si le modèle n'est pas disponible
                if 6.5 <= water_values['ph'] <= 8.5 and water_values['turbidity'] < 5:
                    prediction = 1
                    confidence = 85.0
                else:
                    prediction = 0
                    confidence = 75.0
        except Exception as e:
            print(f"    ⚠️  Erreur lors de la prédiction: {e}")
            # Estimation simple en cas d'erreur
            if 6.5 <= water_values['ph'] <= 8.5 and water_values['turbidity'] < 5:
                prediction = 1
                confidence = 85.0
            else:
                prediction = 0
                confidence = 75.0
        
        # Préparer les données de qualité d'eau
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
        
        # Insérer les données
        record_id = db.insert_water_quality_record(
            zone_id, water_data, prediction, confidence
        )
        
        if record_id:
            status = "✅ Potable" if prediction == 1 else "❌ Non Potable"
            print(f"    → Données ajoutées: {status} (Confiance: {confidence:.1f}%)")
            zones_added += 1
        else:
            print(f"    ❌ Erreur lors de l'ajout des données")
    
    print("\n" + "=" * 60)
    print(f"✅ Terminé!")
    print(f"   - Zones avec données ajoutées: {zones_added}")
    print(f"   - Zones déjà complètes: {zones_skipped}")
    print("=" * 60)
    
    db.disconnect()
    return True

if __name__ == "__main__":
    add_missing_data()












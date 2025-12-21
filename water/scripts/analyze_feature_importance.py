"""
Script pour analyser l'importance des features dans le modèle
"""
import pandas as pd
import numpy as np
import joblib
import os

def analyze_feature_importance():
    """Analyser l'importance des features dans le modèle Random Forest"""
    
    # Charger le modèle
    model = joblib.load('models/water_quality_model.pkl')
    scaler = joblib.load('models/scaler.pkl')
    imputer = joblib.load('models/imputer.pkl')
    
    # Noms des features
    feature_names = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                     'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
    
    # Obtenir l'importance des features
    feature_importance = model.feature_importances_
    
    # Créer un DataFrame pour faciliter l'affichage
    importance_df = pd.DataFrame({
        'Feature': feature_names,
        'Importance': feature_importance
    }).sort_values('Importance', ascending=False)
    
    print("=" * 60)
    print("IMPORTANCE DES PARAMÈTRES DANS LE MODÈLE")
    print("=" * 60)
    print("\nL'importance indique à quel point chaque paramètre")
    print("contribue à la décision de potabilité.\n")
    print(importance_df.to_string(index=False))
    print("\n" + "=" * 60)
    
    # Test avec des exemples mixtes
    print("\n\nEXEMPLES DE PRÉDICTION AVEC PARAMÈTRES MIXTES")
    print("=" * 60)
    
    # Exemple 1: pH et Solids bons, autres faibles
    example1 = {
        'ph': 7.5,           # ✅ Bon
        'Hardness': 50.0,     # ❌ Faible
        'Solids': 20000.0,    # ✅ Bon
        'Chloramines': 2.0,   # ❌ Faible
        'Sulfate': 100.0,     # ❌ Faible
        'Conductivity': 200.0, # ❌ Faible
        'Organic_carbon': 25.0, # ❌ Élevé (mauvais)
        'Trihalomethanes': 30.0, # ❌ Faible
        'Turbidity': 8.0     # ❌ Élevé (mauvais)
    }
    
    # Exemple 2: pH et Solids bons, autres moyens
    example2 = {
        'ph': 7.2,           # ✅ Bon
        'Hardness': 150.0,   # ⚠️ Moyen
        'Solids': 19500.0,   # ✅ Bon
        'Chloramines': 5.0,  # ⚠️ Moyen
        'Sulfate': 250.0,    # ⚠️ Moyen
        'Conductivity': 350.0, # ⚠️ Moyen
        'Organic_carbon': 15.0, # ⚠️ Moyen
        'Trihalomethanes': 55.0, # ⚠️ Moyen
        'Turbidity': 4.5    # ⚠️ Moyen
    }
    
    # Exemple 3: pH et Solids bons, autres très bons
    example3 = {
        'ph': 7.3,           # ✅ Bon
        'Hardness': 200.0,   # ✅ Bon
        'Solids': 20000.0,   # ✅ Bon
        'Chloramines': 7.0,  # ✅ Bon
        'Sulfate': 320.0,    # ✅ Bon
        'Conductivity': 420.0, # ✅ Bon
        'Organic_carbon': 12.0, # ✅ Bon
        'Trihalomethanes': 65.0, # ✅ Bon
        'Turbidity': 3.5    # ✅ Bon
    }
    
    examples = [
        ("Exemple 1: pH et Solids bons, autres faibles", example1),
        ("Exemple 2: pH et Solids bons, autres moyens", example2),
        ("Exemple 3: Tous les paramètres bons", example3)
    ]
    
    for title, features in examples:
        print(f"\n{title}")
        print("-" * 60)
        
        # Préparer les données
        df = pd.DataFrame([features], columns=feature_names)
        df_imputed = pd.DataFrame(imputer.transform(df), columns=feature_names)
        df_scaled = scaler.transform(df_imputed)
        
        # Prédiction
        prediction = model.predict(df_scaled)[0]
        probabilities = model.predict_proba(df_scaled)[0]
        confidence = max(probabilities) * 100
        
        # Afficher les valeurs
        print("\nParamètres:")
        for param, value in features.items():
            status = "✅" if prediction == 1 else "❌"
            print(f"  {param:20s}: {value:8.2f}")
        
        print(f"\nRésultat: {'POTABLE' if prediction == 1 else 'NON POTABLE'}")
        print(f"Confiance: {confidence:.2f}%")
        print(f"Probabilité Potable: {probabilities[1]*100:.2f}%")
        print(f"Probabilité Non Potable: {probabilities[0]*100:.2f}%")
    
    return importance_df

if __name__ == "__main__":
    if os.path.exists('models/water_quality_model.pkl'):
        importance_df = analyze_feature_importance()
    else:
        print("❌ Modèle non trouvé. Exécutez d'abord train_model.py")


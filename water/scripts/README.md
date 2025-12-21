# Scripts Utilitaires

Ce dossier contient les scripts de développement et de maintenance pour le système de qualité d'eau.

## Scripts Disponibles

### Entraînement des Modèles

- **`train_model.py`**: Entraînement du modèle de base
- **`train_model_optimized.py`**: Entraînement du modèle optimisé avec SMOTE, feature selection, etc.

```bash
# Depuis le dossier water/
cd scripts
python train_model_optimized.py
```

### Nettoyage des Données

- **`clean_data.py`**: Nettoie le dataset (supprime outliers, gère les valeurs manquantes)

```bash
python clean_data.py
```

### Base de Données

- **`setup_database.py`**: Crée la base de données et les tables
- **`populate_database.py`**: Peuple la base avec des données d'exemple
- **`add_missing_zone_data.py`**: Ajoute des données manquantes pour les zones existantes
- **`update_database_for_images.py`**: Met à jour la base pour ajouter le support des images

```bash
# Configuration initiale
python setup_database.py
python populate_database.py

# Ajouter des données manquantes
python add_missing_zone_data.py
```

### Analyse

- **`analyze_feature_importance.py`**: Analyse l'importance des features dans le modèle

```bash
python analyze_feature_importance.py
```

### Utilitaires

- **`clear_streamlit_cache.py`**: Vide le cache Streamlit

## Notes

Tous ces scripts doivent être exécutés depuis le dossier `water/` ou avec le bon PYTHONPATH pour accéder aux modules `shared/`.

```bash
# Depuis water/
cd scripts
python train_model_optimized.py

# Ou avec PYTHONPATH
PYTHONPATH=.. python scripts/train_model_optimized.py
```


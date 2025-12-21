# Modules Partagés

Ce dossier contient les modules partagés utilisés par plusieurs composants du système.

## Modules

### `database.py`
Classe `WaterQualityDB` pour l'accès à la base de données MySQL.

**Utilisation:**
```python
from shared.database import WaterQualityDB

db = WaterQualityDB()
if db.connect():
    zones = db.get_all_zones()
```

### `model_wrappers.py`
Wrappers pour les modèles d'ensemble ML:
- `ManualEnsemble`: Ensemble manuel qui moyenne les probabilités
- `OptimizedModelWrapper`: Wrapper pour modèle optimisé avec seuil optimal

**Utilisation:**
```python
from shared.model_wrappers import ManualEnsemble, OptimizedModelWrapper
```

### `simulate.py`
Module de simulation de données de qualité d'eau.

**Fonctions principales:**
- `generate_single_water_sample()`: Génère un échantillon aléatoire
- `simulate_and_analyze()`: Simule et analyse avec le modèle ML
- `get_data_store()`: Récupère l'historique
- `add_to_store()`: Ajoute au store

**Utilisation:**
```python
import shared.simulate as simulate

data, analysis = simulate.simulate_and_analyze(models_dir='models')
```

## Import

Pour utiliser ces modules depuis d'autres dossiers:

```python
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.database import WaterQualityDB
```

Ou depuis le dossier `water/`:

```python
from shared.database import WaterQualityDB
from shared.model_wrappers import ManualEnsemble
import shared.simulate as simulate
```


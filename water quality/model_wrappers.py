"""
Model wrapper classes for ensemble models
These classes must be at module level for pickle compatibility
"""
import numpy as np
from sklearn.metrics import accuracy_score

class ManualEnsemble:
    """Manual ensemble that averages probabilities from multiple models"""
    def __init__(self, models_dict):
        self.models = models_dict
        self.n_models = len(models_dict)
    
    def predict_proba(self, X):
        # Average probabilities from all models
        probas = []
        for name, model in self.models.items():
            try:
                proba = model.predict_proba(X)
                probas.append(proba)
            except:
                # If model fails, skip it
                continue
        
        if len(probas) == 0:
            raise ValueError("No models produced valid predictions")
        
        # Average probabilities
        avg_proba = np.mean(probas, axis=0)
        return avg_proba
    
    def predict(self, X):
        proba = self.predict_proba(X)
        return (proba[:, 1] >= 0.5).astype(int)

class OptimizedModelWrapper:
    """Wrapper for optimized ensemble model compatible with app.py"""
    def __init__(self, ensemble_model, threshold):
        self.ensemble = ensemble_model
        self.threshold = threshold
    
    def predict(self, X):
        """Predict using optimal threshold"""
        proba = self.ensemble.predict_proba(X)
        return (proba[:, 1] >= self.threshold).astype(int)
    
    def predict_proba(self, X):
        """Return probabilities"""
        return self.ensemble.predict_proba(X)
    
    def score(self, X, y):
        """Calculate accuracy score"""
        y_pred = self.predict(X)
        return accuracy_score(y, y_pred)



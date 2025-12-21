"""
Shared modules for water quality system
"""
from .database import WaterQualityDB
from .model_wrappers import ManualEnsemble, OptimizedModelWrapper

# Import simulate module (lazy import to avoid circular dependencies)
try:
    from . import simulate
    __all__ = ['WaterQualityDB', 'ManualEnsemble', 'OptimizedModelWrapper', 'simulate']
except ImportError:
    __all__ = ['WaterQualityDB', 'ManualEnsemble', 'OptimizedModelWrapper']


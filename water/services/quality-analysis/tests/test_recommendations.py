import pytest
import sys, os
# Make the service module importable when running tests locally
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import main as qa_main
from main import StatisticalAnalysis, AnomalyDetection, ModelSummary, ParameterStatus, generate_recommendations


def test_generate_recommendations_parameter_bad():
    stats = [StatisticalAnalysis(
        parameter='ph', mean=9.0, median=9.0, std_dev=0.0, min=9.0, max=9.0, q25=9.0, q75=9.0,
        optimal_range={'min':6.5,'max':8.5}, within_range=0.0
    )]
    anomalies = None
    model = None
    params = [ParameterStatus(parameter='ph', latest_value=9.0, status='bad', deviation=0.5, optimal_range={'min':6.5,'max':8.5}, timestamp='2025-12-08')]
    recs = generate_recommendations(stats, anomalies, model, None, params, partial=False)
    assert any('ph' in r and 'hors plage' in r or 'en dessus' in r or 'Hors' in r for r in recs)


def test_generate_recommendations_partial():
    stats = []
    recs = generate_recommendations(stats, None, None, None, [], partial=True)
    assert any('Résultat partiel' in r for r in recs)

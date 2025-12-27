import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from main import generate_recommendations, StatisticalAnalysis


def test_generate_recommendations_with_none_mean():
    stats = [StatisticalAnalysis(
        parameter='ph', mean=None, median=0.0, std_dev=0.0, min=0.0, max=0.0, q25=0.0, q75=0.0,
        optimal_range={'min':6.5,'max':8.5}, within_range=None
    )]
    # Should not raise and should return a list of recommendations
    recs = generate_recommendations(stats, None, None, None, [], partial=False)
    assert isinstance(recs, list)
    assert len(recs) > 0

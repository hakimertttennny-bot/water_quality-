import sys
sys.path.insert(0, '..')
from main import generate_recommendations, StatisticalAnalysis

s = [StatisticalAnalysis(parameter='ph', mean=None, median=0.0, std_dev=0.0, min=0.0, max=0.0, q25=0.0, q75=0.0, optimal_range={'min':6.5,'max':8.5}, within_range=0.0)]
recs = generate_recommendations(s, None, None, None, [], partial=False)
print('Recommendations:', recs)

import requests, json
r = requests.post('http://localhost:8008/api/analyze', json={'zone_name':'Tetouan South','include_anomalies': True}, timeout=10)
print(r.status_code)
print(json.dumps(r.json(), indent=2, ensure_ascii=False))

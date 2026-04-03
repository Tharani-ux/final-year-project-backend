"""
Unit & integration tests for the Flood Forecasting API
Run: python3 -m pytest tests/ -v
"""

import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app()
    app.config['DATABASE'] = str(tmp_path / 'test.db')
    app.config['TESTING']  = True
    from app.models.database import init_db
    with app.app_context():
        init_db(app)
    with app.test_client() as c:
        yield c


def test_health(client):
    r = client.get('/api/health')
    assert r.status_code == 200
    assert r.get_json()['status'] == 'ok'

def test_seed_grid(client):
    r = client.post('/api/admin/seed-grid')
    d = r.get_json()
    assert d['success'] and d['cells_created'] == 100

def test_seed_grid_idempotent(client):
    client.post('/api/admin/seed-grid')
    r = client.post('/api/admin/seed-grid')
    assert 'Already seeded' in r.get_json()['message']

def test_weather_current(client):
    r = client.get('/api/weather/current')
    d = r.get_json()
    assert r.status_code == 200
    assert 'temperature' in d['weather']
    assert d['weather']['source'] == 'mock'

def test_predict_single_valid(client):
    payload = {
        'latitude': 13.08, 'longitude': 80.27, 'zone_name': 'Test Zone',
        'rainfall_mm': 100, 'soil_moisture_pct': 80, 'elevation_m': 6,
        'river_discharge_m3': 500, 'temperature_c': 30, 'humidity_pct': 88,
        'wind_speed_kmh': 25, 'prev_rainfall_24h': 60
    }
    r = client.post('/api/predict', data=json.dumps(payload), content_type='application/json')
    d = r.get_json()
    assert r.status_code == 200 and d['success']
    assert d['prediction']['risk_label'] in ['Low', 'Medium', 'High', 'Critical']
    assert abs(sum(d['prediction']['probabilities'].values()) - 100.0) < 1.0

def test_predict_missing_fields(client):
    r = client.post('/api/predict', data=json.dumps({'rainfall_mm': 50}),
                    content_type='application/json')
    assert r.status_code == 400

def test_predict_no_body(client):
    assert client.post('/api/predict').status_code == 400

def test_predict_grid_no_cells(client):
    assert client.get('/api/predict/grid').status_code == 404

def test_predict_grid(client):
    client.post('/api/admin/seed-grid')
    r = client.get('/api/predict/grid')
    d = r.get_json()
    assert r.status_code == 200
    assert d['total_cells'] == 100
    assert all(k in d['risk_summary'] for k in ['Low','Medium','High','Critical'])

def test_prediction_history(client):
    payload = {'latitude':13.08,'longitude':80.27,'zone_name':'T Nagar',
               'rainfall_mm':80,'soil_moisture_pct':70,'elevation_m':10,
               'river_discharge_m3':300,'temperature_c':32,'humidity_pct':75,
               'wind_speed_kmh':20,'prev_rainfall_24h':40}
    client.post('/api/predict', data=json.dumps(payload), content_type='application/json')
    r = client.get('/api/predict/history?limit=10')
    d = r.get_json()
    assert r.status_code == 200 and d['count'] >= 1
    assert 'prediction' in d['records'][0]

def test_stats(client):
    r = client.get('/api/admin/stats')
    d = r.get_json()
    assert r.status_code == 200
    assert 'total_predictions' in d['stats']

def test_model_info(client):
    r = client.get('/api/admin/model-info')
    d = r.get_json()
    assert r.status_code == 200
    assert d['model']['n_estimators'] == 200
    assert len(d['model']['feature_names']) == 8

def test_cors_headers(client):
    r = client.get('/api/health')
    assert r.headers.get('Access-Control-Allow-Origin') == '*'

def test_reset_grid(client):
    client.post('/api/admin/seed-grid')
    r = client.post('/api/admin/reset-grid')
    assert r.get_json()['cells_created'] == 100

def test_weather_history(client):
    client.get('/api/weather/current')
    client.get('/api/weather/current')
    r = client.get('/api/weather/history')
    d = r.get_json()
    assert r.status_code == 200 and len(d['snapshots']) >= 2

"""
Routes: /api/predict — single-point and grid flood risk prediction
"""

import json
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from app.models.database import get_db
from app.ml.train_model import predict_flood_risk, load_model
from app.utils.grid_utils import get_grid_features_for_cell
from app.utils.weather import fetch_live_weather

predict_bp = Blueprint('predict', __name__)

try:
    _model, _scaler = load_model('app/ml/flood_model.joblib', 'app/ml/scaler.joblib')
    print("[ML] Model loaded successfully.")
except Exception as e:
    _model, _scaler = None, None
    print(f"[ML] Model not loaded: {e}")


@predict_bp.route('/predict', methods=['POST'])
def predict_single():
    if _model is None:
        return jsonify({'error': 'ML model not loaded'}), 503

    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'No JSON body provided'}), 400

    required = ['rainfall_mm', 'soil_moisture_pct', 'elevation_m']
    missing  = [f for f in required if f not in data]
    if missing:
        return jsonify({'error': f'Missing fields: {missing}'}), 400

    features = {
        'rainfall_mm':        float(data.get('rainfall_mm', 0)),
        'soil_moisture_pct':  float(data.get('soil_moisture_pct', 50)),
        'elevation_m':        float(data.get('elevation_m', 10)),
        'river_discharge_m3': float(data.get('river_discharge_m3', 100)),
        'temperature_c':      float(data.get('temperature_c', 30)),
        'humidity_pct':       float(data.get('humidity_pct', 70)),
        'wind_speed_kmh':     float(data.get('wind_speed_kmh', 15)),
        'prev_rainfall_24h':  float(data.get('prev_rainfall_24h', 0)),
    }

    result = predict_flood_risk(features, _model, _scaler)

    db = get_db()
    cur = db.execute("""
        INSERT INTO flood_records
            (latitude, longitude, zone_name,
             rainfall_mm, soil_moisture_pct, elevation_m, river_discharge_m3,
             temperature_c, humidity_pct, wind_speed_kmh, prev_rainfall_24h,
             risk_level, risk_label, prob_low, prob_medium, prob_high, prob_critical)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        float(data.get('latitude', 13.0827)),
        float(data.get('longitude', 80.2707)),
        data.get('zone_name', 'Unknown'),
        features['rainfall_mm'], features['soil_moisture_pct'],
        features['elevation_m'], features['river_discharge_m3'],
        features['temperature_c'], features['humidity_pct'],
        features['wind_speed_kmh'], features['prev_rainfall_24h'],
        result['risk_level'], result['risk_label'],
        result['probabilities']['Low'], result['probabilities']['Medium'],
        result['probabilities']['High'], result['probabilities']['Critical'],
    ))
    db.commit()
    record_id = cur.lastrowid

    return jsonify({
        'success':   True,
        'record_id': record_id,
        'input':     features,
        'prediction': result,
        'location': {
            'latitude':  float(data.get('latitude', 13.0827)),
            'longitude': float(data.get('longitude', 80.2707)),
            'zone_name': data.get('zone_name', 'Unknown'),
        }
    })


@predict_bp.route('/predict/grid', methods=['GET'])
def predict_grid():
    if _model is None:
        return jsonify({'error': 'ML model not loaded'}), 503

    weather = fetch_live_weather()
    db      = get_db()
    rows    = db.execute('SELECT * FROM grid_cells').fetchall()

    if not rows:
        return jsonify({'error': 'No grid cells. POST /api/admin/seed-grid first.'}), 404

    results      = []
    risk_summary = {0: 0, 1: 0, 2: 0, 3: 0}
    now          = datetime.now(timezone.utc).isoformat()

    for row in rows:
        cell      = dict(row)
        features  = get_grid_features_for_cell(cell, weather)
        prediction = predict_flood_risk(features, _model, _scaler)

        db.execute("""
            UPDATE grid_cells
            SET current_risk_level=?, current_risk_label=?, last_updated=?
            WHERE cell_id=?
        """, (prediction['risk_level'], prediction['risk_label'], now, cell['cell_id']))

        risk_summary[prediction['risk_level']] += 1
        results.append({**cell, 'features': features, 'prediction': prediction})

    db.commit()

    return jsonify({
        'success':      True,
        'total_cells':  len(results),
        'weather':      weather,
        'risk_summary': {
            'Low': risk_summary[0], 'Medium': risk_summary[1],
            'High': risk_summary[2], 'Critical': risk_summary[3],
        },
        'grid': results,
    })


@predict_bp.route('/predict/history', methods=['GET'])
def prediction_history():
    limit   = min(int(request.args.get('limit', 50)), 200)
    db      = get_db()
    rows    = db.execute(
        'SELECT * FROM flood_records ORDER BY timestamp DESC LIMIT ?', (limit,)
    ).fetchall()

    records = []
    for r in rows:
        row = dict(r)
        records.append({
            'id': row['id'], 'timestamp': row['timestamp'],
            'latitude': row['latitude'], 'longitude': row['longitude'],
            'zone_name': row['zone_name'],
            'features': {k: row[k] for k in [
                'rainfall_mm','soil_moisture_pct','elevation_m',
                'river_discharge_m3','temperature_c','humidity_pct',
                'wind_speed_kmh','prev_rainfall_24h'
            ]},
            'prediction': {
                'risk_level': row['risk_level'], 'risk_label': row['risk_label'],
                'probabilities': {
                    'Low': row['prob_low'], 'Medium': row['prob_medium'],
                    'High': row['prob_high'], 'Critical': row['prob_critical'],
                }
            }
        })

    return jsonify({'success': True, 'count': len(records), 'records': records})

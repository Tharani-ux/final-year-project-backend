"""
Routes: /api/admin — seeding, stats, model info
"""

from datetime import datetime, timezone
from flask import Blueprint, jsonify
from app.models.database import get_db
from app.utils.grid_utils import generate_chennai_grid
from app.ml.train_model import load_model

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/admin/seed-grid', methods=['POST'])
def seed_grid():
    db      = get_db()
    existing = db.execute('SELECT COUNT(*) FROM grid_cells').fetchone()[0]

    if existing > 0:
        return jsonify({'success': True, 'message': f'Already seeded ({existing} cells).'})

    cells = generate_chennai_grid(rows=10, cols=10)
    for c in cells:
        db.execute("""
            INSERT OR IGNORE INTO grid_cells
                (cell_id, latitude, longitude, elevation_m, zone_name, area_type,
                 current_risk_level, current_risk_label, last_updated)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            c['cell_id'], c['latitude'], c['longitude'], c['elevation_m'],
            c['zone_name'], c['area_type'], 0, 'Low',
            datetime.now(timezone.utc).isoformat()
        ))
    db.commit()

    return jsonify({'success': True, 'cells_created': len(cells),
                    'message': 'Chennai grid seeded successfully.'})


@admin_bp.route('/admin/reset-grid', methods=['POST'])
def reset_grid():
    db = get_db()
    db.execute('DELETE FROM grid_cells')
    db.commit()

    cells = generate_chennai_grid(rows=10, cols=10)
    for c in cells:
        db.execute("""
            INSERT INTO grid_cells
                (cell_id, latitude, longitude, elevation_m, zone_name, area_type,
                 current_risk_level, current_risk_label, last_updated)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            c['cell_id'], c['latitude'], c['longitude'], c['elevation_m'],
            c['zone_name'], c['area_type'], 0, 'Low',
            datetime.now(timezone.utc).isoformat()
        ))
    db.commit()
    return jsonify({'success': True, 'cells_created': len(cells)})


@admin_bp.route('/admin/stats', methods=['GET'])
def stats():
    db = get_db()

    total_preds   = db.execute('SELECT COUNT(*) FROM flood_records').fetchone()[0]
    total_weather = db.execute('SELECT COUNT(*) FROM weather_snapshots').fetchone()[0]
    total_cells   = db.execute('SELECT COUNT(*) FROM grid_cells').fetchone()[0]

    risk_counts = {}
    for label in ['Low', 'Medium', 'High', 'Critical']:
        n = db.execute(
            'SELECT COUNT(*) FROM flood_records WHERE risk_label=?', (label,)
        ).fetchone()[0]
        risk_counts[label] = n

    high_zones = db.execute(
        'SELECT zone_name, current_risk_label FROM grid_cells WHERE current_risk_level >= 2'
    ).fetchall()

    return jsonify({
        'success': True,
        'stats': {
            'total_predictions':  total_preds,
            'total_weather_logs': total_weather,
            'total_grid_cells':   total_cells,
            'risk_distribution':  risk_counts,
            'high_risk_zones': [
                {'zone': r['zone_name'], 'risk': r['current_risk_label']}
                for r in high_zones
            ],
        }
    })


@admin_bp.route('/admin/model-info', methods=['GET'])
def model_info():
    try:
        model, _ = load_model()
        return jsonify({
            'success': True,
            'model': {
                'type':          'RandomForestClassifier',
                'n_estimators':  model.n_estimators,
                'max_depth':     model.max_depth,
                'n_features':    model.n_features_in_,
                'classes':       model.classes_.tolist(),
                'class_labels':  ['Low', 'Medium', 'High', 'Critical'],
                'feature_names': [
                    'rainfall_mm', 'soil_moisture_pct', 'elevation_m',
                    'river_discharge_m3', 'temperature_c', 'humidity_pct',
                    'wind_speed_kmh', 'prev_rainfall_24h'
                ],
                'feature_importances': dict(zip(
                    ['rainfall_mm', 'soil_moisture_pct', 'elevation_m',
                     'river_discharge_m3', 'temperature_c', 'humidity_pct',
                     'wind_speed_kmh', 'prev_rainfall_24h'],
                    [round(float(x), 4) for x in model.feature_importances_]
                )),
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

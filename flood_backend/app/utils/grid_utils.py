"""
Utility: Generate geographic grid cells for the target region (Chennai, Tamil Nadu).
Creates an N×N grid covering the bounding box with elevation and zone metadata.
"""

import numpy as np
from datetime import datetime, timezone


def generate_chennai_grid(rows=10, cols=10):
    """
    Generate grid cells covering Chennai metropolitan area.
    Bounding box: lat 12.85–13.20, lon 80.10–80.35
    Returns list of dicts for seeding GridCell table.
    """
    lat_min, lat_max = 12.85, 13.20
    lon_min, lon_max = 80.10, 80.35

    lats = np.linspace(lat_min, lat_max, rows)
    lons = np.linspace(lon_min, lon_max, cols)

    # Rough zone names by latitude (N to S across Chennai)
    zone_map = {
        0: 'Tiruvallur District',
        1: 'Ambattur',
        2: 'Anna Nagar',
        3: 'Kilpauk',
        4: 'Egmore',
        5: 'T Nagar',
        6: 'Adyar',
        7: 'Velachery',
        8: 'Tambaram',
        9: 'Chromepet',
    }

    area_types = ['residential', 'industrial', 'commercial', 'agricultural', 'coastal']

    cells = []
    np.random.seed(0)

    for i, lat in enumerate(lats):
        for j, lon in enumerate(lons):
            # Simulate elevation: coastal areas lower, inland higher
            base_elev = max(0, (lon - 80.10) * 40 + np.random.uniform(-2, 4))
            cell = {
                'cell_id':           f'CELL_{i:02d}_{j:02d}',
                'latitude':          round(float(lat), 5),
                'longitude':         round(float(lon), 5),
                'elevation_m':       round(float(base_elev), 2),
                'zone_name':         zone_map.get(i, f'Zone_{i}'),
                'area_type':         np.random.choice(area_types),
                'current_risk_level': 0,
                'current_risk_label': 'Low',
                'last_updated':       datetime.now(timezone.utc),
            }
            cells.append(cell)

    return cells


def get_grid_features_for_cell(cell, weather=None):
    """
    Build a feature dict for a grid cell, optionally augmented with live weather.
    Falls back to synthetic values if weather is unavailable.
    """
    import numpy as np

    np.random.seed(int(cell['latitude'] * 1000) % 9999)

    rainfall    = weather.get('rainfall_1h', 0.0) * 3 if weather else np.random.exponential(20)
    humidity    = weather.get('humidity', 70.0) if weather else np.random.uniform(50, 95)
    temperature = weather.get('temperature', 30.0) if weather else np.random.uniform(24, 38)
    wind_speed  = weather.get('wind_speed', 15.0) if weather else np.random.uniform(5, 40)

    return {
        'rainfall_mm':        round(float(rainfall), 2),
        'soil_moisture_pct':  round(float(np.random.uniform(30, 90)), 2),
        'elevation_m':        cell['elevation_m'],
        'river_discharge_m3': round(float(np.random.exponential(200)), 2),
        'temperature_c':      round(float(temperature), 2),
        'humidity_pct':       round(float(humidity), 2),
        'wind_speed_kmh':     round(float(wind_speed), 2),
        'prev_rainfall_24h':  round(float(np.random.exponential(15)), 2),
    }

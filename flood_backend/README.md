# 🌊 Flood Forecasting Backend — ML + Flask REST API

Final Year Project | ML-Based 3D Flood Forecasting Web Platform

---

## Project Structure

```
flood_backend/
├── run.py                        # Entry point
├── requirements.txt              # Python dependencies
├── .env                          # Environment variables
├── app/
│   ├── __init__.py               # Flask app factory
│   ├── ml/
│   │   └── train_model.py        # ML model (Random Forest) — train & predict
│   ├── models/
│   │   └── database.py           # SQLite3 database schema & helpers
│   ├── routes/
│   │   ├── predict.py            # POST /api/predict, GET /api/predict/grid
│   │   ├── weather.py            # GET /api/weather/current
│   │   └── admin.py              # POST /api/admin/seed-grid, GET /api/admin/stats
│   └── utils/
│       ├── grid_utils.py         # Chennai 10x10 grid generator
│       └── weather.py            # OpenWeatherMap API (with mock fallback)
└── tests/
    └── test_api.py               # Full test suite (requires pytest)
```

---

## Quickstart

### 1. Install dependencies
```bash
pip install flask scikit-learn numpy pandas joblib python-dotenv
```

### 2. Train the ML model
```bash
cd flood_backend
python3 app/ml/train_model.py
```
This generates `app/ml/flood_model.joblib` and `app/ml/scaler.joblib` (88.6% accuracy).

### 3. Run the API server
```bash
python3 run.py
```
Server starts at: `http://localhost:5000`

---

## API Reference

### Health
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Server health check |

### Prediction
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/predict` | Single-point flood risk prediction |
| GET | `/api/predict/grid` | Batch predict all 100 grid cells |
| GET | `/api/predict/history` | Last N predictions from DB |

#### POST /api/predict — Request Body
```json
{
  "latitude": 13.0827,
  "longitude": 80.2707,
  "zone_name": "Egmore",
  "rainfall_mm": 120,
  "soil_moisture_pct": 85,
  "elevation_m": 5,
  "river_discharge_m3": 600,
  "temperature_c": 29,
  "humidity_pct": 90,
  "wind_speed_kmh": 30,
  "prev_rainfall_24h": 80
}
```

#### Response
```json
{
  "success": true,
  "record_id": 1,
  "prediction": {
    "risk_level": 1,
    "risk_label": "Medium",
    "risk_color": "#eab308",
    "probabilities": {
      "Low": 0.85, "Medium": 79.94, "High": 19.2, "Critical": 0.0
    }
  }
}
```

### Weather
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/weather/current` | Live weather (mock or OpenWeatherMap) |
| GET | `/api/weather/history` | Last 24 weather snapshots |

### Admin
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/admin/seed-grid` | Seed 100 Chennai grid cells |
| POST | `/api/admin/reset-grid` | Clear & re-seed grid |
| GET | `/api/admin/stats` | Platform statistics |
| GET | `/api/admin/model-info` | ML model metadata & feature importances |

---

## ML Model Details

- **Algorithm**: Random Forest Classifier (200 trees, max_depth=12)
- **Accuracy**: 88.6% on held-out test set
- **Training data**: 5000 synthetic samples (realistic Chennai flood parameters)
- **Features** (8 inputs):
  1. `rainfall_mm` — Current rainfall in mm
  2. `soil_moisture_pct` — Soil saturation %
  3. `elevation_m` — Terrain elevation in metres
  4. `river_discharge_m3` — River flow rate m³/s
  5. `temperature_c` — Air temperature °C
  6. `humidity_pct` — Relative humidity %
  7. `wind_speed_kmh` — Wind speed km/h
  8. `prev_rainfall_24h` — Rainfall in past 24 hours mm

- **Output classes**: Low (0) | Medium (1) | High (2) | Critical (3)
- **Top feature**: `soil_moisture_pct` (41.8% importance)

---

## Environment Variables (.env)

```
FLASK_ENV=development
SECRET_KEY=flood-forecast-secret-key-2024
DATABASE_URL=sqlite:///flood_forecast.db
OPENWEATHER_API_KEY=your_api_key_here    ← add real key for live weather
TARGET_CITY=Chennai
TARGET_LAT=13.0827
TARGET_LON=80.2707
```

---

## Frontend Integration

The API supports CORS (`*`) — connect your React frontend directly:

```javascript
// Example: fetch grid data for 3D map
const res = await fetch('http://localhost:5000/api/predict/grid');
const { grid, risk_summary } = await res.json();
// grid[] contains { latitude, longitude, elevation_m, prediction: { risk_level, risk_color } }
```

---

## Running Tests

```bash
pip install pytest
python3 -m pytest tests/ -v
```

15 tests covering all routes, edge cases, CORS headers, and ML predictions.

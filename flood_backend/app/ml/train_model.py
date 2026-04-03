"""
Flood Forecasting ML Model
Trains a Random Forest classifier on flood risk data.
Features: rainfall, soil_moisture, elevation, river_discharge, temperature, humidity
Output: flood_risk (0=Low, 1=Medium, 2=High, 3=Critical)
"""

import numpy as np
import pandas as pd
import joblib
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, accuracy_score


def generate_training_data(n_samples=5000, seed=42):
    """Generate realistic synthetic flood training data for a region like Chennai."""
    np.random.seed(seed)

    # Feature generation with realistic ranges
    rainfall_mm        = np.random.exponential(scale=30, size=n_samples).clip(0, 400)
    soil_moisture_pct  = np.random.uniform(10, 100, n_samples)
    elevation_m        = np.random.exponential(scale=15, size=n_samples).clip(0, 120)
    river_discharge_m3 = np.random.exponential(scale=200, size=n_samples).clip(0, 3000)
    temperature_c      = np.random.uniform(20, 42, n_samples)
    humidity_pct       = np.random.uniform(40, 100, n_samples)
    wind_speed_kmh     = np.random.uniform(0, 80, n_samples)
    prev_rainfall_24h  = np.random.exponential(scale=20, size=n_samples).clip(0, 300)

    # Risk score formula based on domain knowledge
    risk_score = (
        (rainfall_mm / 400)         * 35 +
        (soil_moisture_pct / 100)   * 20 +
        (1 - elevation_m / 120)     * 15 +
        (river_discharge_m3 / 3000) * 20 +
        (humidity_pct / 100)        * 5  +
        (prev_rainfall_24h / 300)   * 5
    )

    # Add noise
    risk_score += np.random.normal(0, 3, n_samples)
    risk_score = risk_score.clip(0, 100)

    # Label encoding: 0=Low, 1=Medium, 2=High, 3=Critical
    labels = np.digitize(risk_score, bins=[25, 50, 75]) 

    df = pd.DataFrame({
        'rainfall_mm':        rainfall_mm,
        'soil_moisture_pct':  soil_moisture_pct,
        'elevation_m':        elevation_m,
        'river_discharge_m3': river_discharge_m3,
        'temperature_c':      temperature_c,
        'humidity_pct':       humidity_pct,
        'wind_speed_kmh':     wind_speed_kmh,
        'prev_rainfall_24h':  prev_rainfall_24h,
        'flood_risk':         labels
    })

    return df


def train_model(save_path='app/ml/flood_model.joblib', scaler_path='app/ml/scaler.joblib'):
    """Train Random Forest and save model + scaler."""
    print("Generating training data...")
    df = generate_training_data(n_samples=5000)

    feature_cols = [
        'rainfall_mm', 'soil_moisture_pct', 'elevation_m',
        'river_discharge_m3', 'temperature_c', 'humidity_pct',
        'wind_speed_kmh', 'prev_rainfall_24h'
    ]

    X = df[feature_cols].values
    y = df['flood_risk'].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled  = scaler.transform(X_test)

    # Train Random Forest
    print("Training Random Forest model...")
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=4,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train_scaled, y_train)

    # Evaluate
    y_pred = model.predict(X_test_scaled)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nModel Accuracy: {acc:.4f}")
    print("\nClassification Report:")
    unique_labels = sorted(set(y_test))
    label_names = ['Low', 'Medium', 'High', 'Critical']
    present_names = [label_names[i] for i in unique_labels]
    print(classification_report(
        y_test, y_pred,
        labels=unique_labels,
        target_names=present_names
    ))

    # Feature importance
    importances = dict(zip(feature_cols, model.feature_importances_))
    print("\nFeature Importances:")
    for feat, imp in sorted(importances.items(), key=lambda x: -x[1]):
        print(f"  {feat}: {imp:.4f}")

    # Save model and scaler
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    joblib.dump(model, save_path)
    joblib.dump(scaler, scaler_path)
    print(f"\nModel saved to: {save_path}")
    print(f"Scaler saved to: {scaler_path}")

    return model, scaler, acc, importances


def load_model(model_path='app/ml/flood_model.joblib', scaler_path='app/ml/scaler.joblib'):
    """Load saved model and scaler."""
    model  = joblib.load(model_path)
    scaler = joblib.load(scaler_path)
    return model, scaler


def predict_flood_risk(features: dict, model, scaler):
    """
    Predict flood risk for given input features.
    features: dict with keys matching feature_cols
    Returns: { risk_level, risk_label, probabilities }
    """
    feature_cols = [
        'rainfall_mm', 'soil_moisture_pct', 'elevation_m',
        'river_discharge_m3', 'temperature_c', 'humidity_pct',
        'wind_speed_kmh', 'prev_rainfall_24h'
    ]
    RISK_LABELS = {0: 'Low', 1: 'Medium', 2: 'High', 3: 'Critical'}
    RISK_COLORS = {0: '#22c55e', 1: '#eab308', 2: '#f97316', 3: '#ef4444'}

    X = np.array([[features.get(f, 0) for f in feature_cols]])
    X_scaled = scaler.transform(X)

    risk_level  = int(model.predict(X_scaled)[0])
    raw_proba   = model.predict_proba(X_scaled)[0]

    # Map class indices to probabilities (model may not have all 4 classes)
    class_list  = list(model.classes_)
    proba_map   = {int(cls): float(p) for cls, p in zip(class_list, raw_proba)}
    full_proba  = {i: proba_map.get(i, 0.0) for i in range(4)}

    return {
        'risk_level':    risk_level,
        'risk_label':    RISK_LABELS[risk_level],
        'risk_color':    RISK_COLORS[risk_level],
        'probabilities': {
            'Low':      round(full_proba[0] * 100, 2),
            'Medium':   round(full_proba[1] * 100, 2),
            'High':     round(full_proba[2] * 100, 2),
            'Critical': round(full_proba[3] * 100, 2),
        }
    }


if __name__ == '__main__':
    train_model()

"""
Database layer using stdlib sqlite3 — no ORM required.
"""

import sqlite3
import os
from flask import g


def get_db():
    from flask import current_app
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db():
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db(app):
    with app.app_context():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS flood_records (
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp          TEXT DEFAULT (datetime('now')),
                latitude           REAL,
                longitude          REAL,
                zone_name          TEXT,
                rainfall_mm        REAL,
                soil_moisture_pct  REAL,
                elevation_m        REAL,
                river_discharge_m3 REAL,
                temperature_c      REAL,
                humidity_pct       REAL,
                wind_speed_kmh     REAL,
                prev_rainfall_24h  REAL,
                risk_level         INTEGER,
                risk_label         TEXT,
                prob_low           REAL,
                prob_medium        REAL,
                prob_high          REAL,
                prob_critical      REAL
            );

            CREATE TABLE IF NOT EXISTS weather_snapshots (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                fetched_at  TEXT DEFAULT (datetime('now')),
                city        TEXT,
                latitude    REAL,
                longitude   REAL,
                temperature REAL,
                humidity    REAL,
                rainfall_1h REAL,
                wind_speed  REAL,
                description TEXT,
                raw_json    TEXT
            );

            CREATE TABLE IF NOT EXISTS grid_cells (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                cell_id             TEXT UNIQUE,
                latitude            REAL,
                longitude           REAL,
                elevation_m         REAL,
                zone_name           TEXT,
                area_type           TEXT,
                current_risk_level  INTEGER DEFAULT 0,
                current_risk_label  TEXT DEFAULT 'Low',
                last_updated        TEXT
            );
        """)
        db.commit()

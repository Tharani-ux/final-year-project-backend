"""
Routes: /api/weather
"""

import json
from flask import Blueprint, jsonify, request
from app.models.database import get_db
from app.utils.weather import fetch_live_weather

weather_bp = Blueprint('weather', __name__)


@weather_bp.route('/weather/current', methods=['GET'])
def current_weather():
    city = request.args.get('city', 'Chennai')
    lat  = float(request.args.get('lat', 13.0827))
    lon  = float(request.args.get('lon', 80.2707))

    weather = fetch_live_weather(city=city, lat=lat, lon=lon)
    db      = get_db()
    db.execute("""
        INSERT INTO weather_snapshots
            (city, latitude, longitude, temperature, humidity,
             rainfall_1h, wind_speed, description, raw_json)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, (
        weather['city'], weather['latitude'], weather['longitude'],
        weather['temperature'], weather['humidity'], weather['rainfall_1h'],
        weather['wind_speed'], weather['description'], weather.get('raw_json','{}'),
    ))
    db.commit()

    return jsonify({'success': True, 'weather': weather})


@weather_bp.route('/weather/history', methods=['GET'])
def weather_history():
    db   = get_db()
    rows = db.execute(
        'SELECT * FROM weather_snapshots ORDER BY fetched_at DESC LIMIT 24'
    ).fetchall()

    snaps = [dict(r) for r in rows]
    return jsonify({'success': True, 'snapshots': snaps})

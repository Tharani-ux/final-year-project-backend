"""
Weather utility: fetches live data from OpenWeatherMap API.
Falls back to realistic mock data if API key is missing or call fails.
"""

import os
import json
import random
from datetime import datetime, timezone


def fetch_live_weather(city='Chennai', lat=13.0827, lon=80.2707):
    """
    Fetch current weather from OpenWeatherMap.
    Returns dict with temperature, humidity, rainfall, wind_speed.
    Falls back to mock data automatically.
    """
    api_key = os.getenv('OPENWEATHER_API_KEY', '')

    if api_key and api_key != 'your_api_key_here':
        try:
            import urllib.request
            url = (
                f"https://api.openweathermap.org/data/2.5/weather"
                f"?lat={lat}&lon={lon}&appid={api_key}&units=metric"
            )
            with urllib.request.urlopen(url, timeout=5) as response:
                data = json.loads(response.read())
                return _parse_owm_response(data)
        except Exception as e:
            print(f"[Weather] API call failed: {e}. Using mock data.")

    return _mock_weather(city)


def _parse_owm_response(data):
    rain = data.get('rain', {})
    return {
        'city':         data.get('name', 'Unknown'),
        'temperature':  data['main']['temp'],
        'humidity':     data['main']['humidity'],
        'rainfall_1h':  rain.get('1h', 0.0),
        'wind_speed':   data['wind']['speed'] * 3.6,  # m/s to km/h
        'description':  data['weather'][0]['description'],
        'latitude':     data['coord']['lat'],
        'longitude':    data['coord']['lon'],
        'raw_json':     json.dumps(data),
        'source':       'openweathermap',
    }


def _mock_weather(city):
    """Realistic mock weather data for Chennai."""
    random.seed(int(datetime.now(timezone.utc).hour))
    hour = datetime.now(timezone.utc).hour

    # Simulate monsoon season variability
    is_monsoon = True
    base_rain  = random.uniform(5, 45) if is_monsoon else random.uniform(0, 5)

    return {
        'city':         city,
        'temperature':  round(random.uniform(26, 36), 1),
        'humidity':     round(random.uniform(65, 95), 1),
        'rainfall_1h':  round(base_rain, 2),
        'wind_speed':   round(random.uniform(8, 35), 1),
        'description':  random.choice([
            'light rain', 'moderate rain', 'heavy intensity rain',
            'overcast clouds', 'broken clouds', 'thunderstorm with rain'
        ]),
        'latitude':     13.0827,
        'longitude':    80.2707,
        'raw_json':     '{}',
        'source':       'mock',
    }

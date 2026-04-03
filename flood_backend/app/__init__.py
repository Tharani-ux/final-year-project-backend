"""
Flask Application Factory — uses stdlib sqlite3 only (no flask-sqlalchemy needed)
"""

import os
from flask import Flask, jsonify
from app.models.database import init_db, close_db


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret')
    app.config['DATABASE']   = os.path.join(os.getcwd(), 'flood_forecast.db')

    @app.after_request
    def add_cors(response):
        response.headers['Access-Control-Allow-Origin']  = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,DELETE,OPTIONS'
        return response

    @app.teardown_appcontext
    def teardown_db(error):
        close_db()

    with app.app_context():
        init_db(app)

    from app.routes.predict import predict_bp
    from app.routes.weather import weather_bp
    from app.routes.admin   import admin_bp

    app.register_blueprint(predict_bp, url_prefix='/api')
    app.register_blueprint(weather_bp, url_prefix='/api')
    app.register_blueprint(admin_bp,   url_prefix='/api')

    @app.route('/api/health')
    def health():
        return jsonify({'status': 'ok', 'service': 'Flood Forecasting API v1.0'})

    return app

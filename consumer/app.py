"""Flask application exposing the live health-device dashboard."""
from flask import Flask, jsonify, render_template

from consumer.store import HealthDataStore


def create_app(store: HealthDataStore) -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/latest")
    def latest():
        return jsonify(store.latest_readings())

    @app.get("/api/events")
    def events():
        return jsonify(store.recent_events())

    @app.get("/api/stats")
    def stats():
        return jsonify(store.stats())

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    return app

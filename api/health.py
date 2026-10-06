from flask import jsonify
from sqlalchemy import text

from extensions import db


def register_health_routes(app):

    @app.get("/api/")
    def api_root():
        return jsonify({
            "name": "KampusX API",
            "status": "online",
            "version": "1.0"
        })

    @app.get("/api/health")
    def api_health():

        database_status = "connected"

        try:
            db.session.execute(
                text("SELECT 1")
            )

        except Exception:
            db.session.rollback()
            database_status = "unavailable"

        return jsonify({
            "status": (
                "ok"
                if database_status == "connected"
                else "degraded"
            ),
            "service": "KampusX API",
            "database": database_status
        }), (
            200
            if database_status == "connected"
            else 503
        )
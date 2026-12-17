from flask import Blueprint, current_app, jsonify, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import get_db
from app.services import dashboard_service

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    data = dashboard_service.obtener_indicadores(db)
    return render_template("dashboard.html", data=data)


@main_bp.route("/health")
def health():
    try:
        db = current_app.extensions["mongo_db"]
        db.command("ping")
        db_status = "ok"
    except Exception as exc:
        current_app.logger.warning("Health check falló: %s", exc)
        db_status = "error"
    return (
        jsonify(status="ok" if db_status == "ok" else "degraded", database=db_status),
        200 if db_status == "ok" else 503,
    )
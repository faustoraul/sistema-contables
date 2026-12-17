from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import current_user

from app.extensions import get_db
from app.services import periodos_service
from app.utils.decorators import permission_required

periodos_bp = Blueprint("periodos", __name__, url_prefix="/contabilidad/periodos")


@periodos_bp.route("/", methods=["GET"])
@permission_required("contabilidad:view")
def list_():
    db = get_db()
    periodos = list(db.periodos.find().sort([("anio", -1), ("mes", -1)]))
    return render_template("periodos/list.html", periodos=periodos)


@periodos_bp.route("/cerrar/<int:anio>/<int:mes>", methods=["POST"])
@permission_required("contabilidad:void")
def cerrar(anio, mes):
    db = get_db()
    try:
        periodos_service.cerrar_periodo(db, anio, mes, user_id=current_user.id)
        flash(f"Período {anio}-{mes:02d} cerrado.", "success")
    except periodos_service.PeriodoError as e:
        flash(str(e), "danger")
    return redirect(url_for("periodos.list_"))


@periodos_bp.route("/bloquear/<int:anio>/<int:mes>", methods=["POST"])
@permission_required("contabilidad:void")
def bloquear(anio, mes):
    db = get_db()
    try:
        periodos_service.bloquear_periodo(db, anio, mes, user_id=current_user.id)
        flash(f"Período {anio}-{mes:02d} bloqueado.", "success")
    except periodos_service.PeriodoError as e:
        flash(str(e), "danger")
    return redirect(url_for("periodos.list_"))


@periodos_bp.route("/reabrir/<int:anio>/<int:mes>", methods=["POST"])
@permission_required("contabilidad:void")
def reabrir(anio, mes):
    db = get_db()
    try:
        periodos_service.reabrir_periodo(db, anio, mes, user_id=current_user.id)
        flash(f"Período {anio}-{mes:02d} reabierto.", "success")
    except periodos_service.PeriodoError as e:
        flash(str(e), "danger")
    return redirect(url_for("periodos.list_"))
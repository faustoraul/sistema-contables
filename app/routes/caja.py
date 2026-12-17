from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import current_user
from app.extensions import get_db
from app.services import caja_service
from app.forms.caja import AperturaForm, CierreForm
from app.utils.decorators import permission_required

caja_bp = Blueprint("caja", __name__, url_prefix="/caja")

@caja_bp.route("/", methods=["GET"])
@permission_required("caja:view")
def index():
    db = get_db()
    turno_actual = caja_service.obtener_turno_abierto(db)
    historial = caja_service.listar_turnos(db)
    
    form_apertura = AperturaForm()
    form_cierre = CierreForm()
    
    if turno_actual:
        form_cierre.efectivo_contado.data = turno_actual["efectivo_esperado"].to_decimal()
        
    return render_template(
        "caja/index.html", 
        turno=turno_actual, 
        historial=historial,
        form_apertura=form_apertura,
        form_cierre=form_cierre
    )

@caja_bp.route("/abrir", methods=["POST"])
@permission_required("caja:create")
def abrir():
    db = get_db()
    form = AperturaForm()
    if form.validate_on_submit():
        try:
            caja_service.aperturar_caja(
                db, fondo_inicial=form.fondo_inicial.data,
                user_id=current_user.id, notas=form.notas.data
            )
            flash("Caja abierta exitosamente.", "success")
        except caja_service.CajaError as e:
            flash(str(e), "danger")
    return redirect(url_for("caja.index"))

@caja_bp.route("/cerrar", methods=["POST"])
@permission_required("caja:edit")
def cerrar():
    db = get_db()
    turno = caja_service.obtener_turno_abierto(db)
    if not turno:
        flash("No hay caja abierta.", "warning")
        return redirect(url_for("caja.index"))

    form = CierreForm()
    if form.validate_on_submit():
        try:
            dif = caja_service.cerrar_caja(
                db, db.client, turno["_id"], 
                efectivo_contado=form.efectivo_contado.data,
                user_id=current_user.id, notas=form.notas.data
            )
            if dif < 0:
                flash(f"Caja cerrada. Faltante: RD$ {abs(dif)}", "warning")
            elif dif > 0:
                flash(f"Caja cerrada. Sobrante: RD$ {dif}", "info")
            else:
                flash("Caja cerrada perfectamente cuadrada.", "success")
        except caja_service.CajaError as e:
            flash(str(e), "danger")
    return redirect(url_for("caja.index"))
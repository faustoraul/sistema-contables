from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import current_user
from app.extensions import get_db
from app.services import gastos_service
from app.forms.gasto import GastoForm
from app.utils.decorators import permission_required

gastos_bp = Blueprint("gastos", __name__, url_prefix="/gastos")

@gastos_bp.route("/", methods=["GET"])
@permission_required("pagos:view")
def list_():
    db = get_db()
    gastos = gastos_service.listar_gastos(db)
    return render_template("gastos/list.html", gastos=gastos)

@gastos_bp.route("/nuevo", methods=["GET", "POST"])
@permission_required("pagos:create")
def nuevo():
    db = get_db()
    form = GastoForm()
    
    # Poblar cuentas de gasto (que empiecen con 6)
    cuentas_gasto = list(db.cuentas.find({"tipo": "gasto", "activa": True}).sort("codigo", 1))
    form.cuenta_gasto_id.choices = [(str(c["_id"]), f"{c['codigo']} - {c['nombre']}") for c in cuentas_gasto]

    if form.validate_on_submit():
        try:
            numero = gastos_service.registrar_gasto(
                db, db.client,
                fecha=form.fecha.data,
                cuenta_gasto_id=form.cuenta_gasto_id.data,
                monto=form.monto.data,
                concepto=form.concepto.data,
                medio_pago=form.medio_pago.data,
                user_id=current_user.id
            )
            flash(f"Gasto registrado exitosamente. Comprobante: {numero}", "success")
            return redirect(url_for("gastos.list_"))
        except gastos_service.GastoError as e:
            flash(str(e), "danger")

    return render_template("gastos/form.html", form=form)
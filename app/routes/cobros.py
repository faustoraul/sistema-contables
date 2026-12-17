from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import get_db
from app.services import cobros_service
from app.forms.cobro import CobroForm
from app.utils.decorators import permission_required

cobros_bp = Blueprint("cobros", __name__, url_prefix="/cobros")

@cobros_bp.route("/", methods=["GET"])
@permission_required("cuentas_por_cobrar:view")
def list_():
    db = get_db()
    estado = request.args.get("estado") or "pendientes"
    cxc_list = cobros_service.listar_cxc(db, estado=estado)
    
    return render_template("cobros/list.html", cxc_list=cxc_list, filtros={"estado": estado})

@cobros_bp.route("/<id>", methods=["GET"])
@permission_required("cuentas_por_cobrar:view")
def detalle(id):
    db = get_db()
    cxc = cobros_service.get_cxc(db, id)
    if not cxc:
        flash("Cuenta por cobrar no encontrada.", "warning")
        return redirect(url_for("cobros.list_"))
    
    cliente = db.clientes.find_one({"_id": cxc["cliente_id"]})
    factura = db.facturas.find_one({"_id": cxc["factura_id"]})
    
    form = CobroForm()
    # Sugerir el saldo pendiente por defecto
    form.monto.data = cxc["saldo_pendiente"].to_decimal()
    
    return render_template("cobros/detalle.html", cxc=cxc, cliente=cliente, factura=factura, form=form)

@cobros_bp.route("/<id>/abonar", methods=["POST"])
@permission_required("cuentas_por_cobrar:create")
def abonar(id):
    db = get_db()
    form = CobroForm()
    if form.validate_on_submit():
        try:
            recibo = cobros_service.registrar_abono(
                db, db.client, id, 
                monto=form.monto.data, 
                user_id=current_user.id,
                nota=form.nota.data,
                medio=form.medio.data
            )
            flash(f"Abono registrado exitosamente. Recibo: {recibo}", "success")
            return redirect(url_for("cobros.detalle", id=id))
        except cobros_service.CobroError as e:
            flash(str(e), "danger")
    return redirect(url_for("cobros.detalle", id=id))
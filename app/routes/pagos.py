from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import get_db
from app.services import pagos_service
from app.forms.pago import PagoForm
from app.utils.decorators import permission_required

pagos_bp = Blueprint("pagos", __name__, url_prefix="/pagos")

@pagos_bp.route("/", methods=["GET"])
@permission_required("cuentas_por_pagar:view")
def list_():
    db = get_db()
    estado = request.args.get("estado") or "pendientes"
    cxp_list = pagos_service.listar_cxp(db, estado=estado)
    return render_template("pagos/list.html", cxp_list=cxp_list, filtros={"estado": estado})

@pagos_bp.route("/<id>", methods=["GET"])
@permission_required("cuentas_por_pagar:view")
def detalle(id):
    db = get_db()
    cxp = pagos_service.get_cxp(db, id)
    if not cxp:
        flash("Cuenta por pagar no encontrada.", "warning")
        return redirect(url_for("pagos.list_"))
    
    proveedor = db.proveedores.find_one({"_id": cxp["proveedor_id"]})
    compra = db.compras.find_one({"_id": cxp["compra_id"]})
    
    form = PagoForm()
    form.monto.data = cxp["saldo_pendiente"].to_decimal()
    
    return render_template("pagos/detalle.html", cxp=cxp, proveedor=proveedor, compra=compra, form=form)

@pagos_bp.route("/<id>/pagar", methods=["POST"])
@permission_required("cuentas_por_pagar:create")
def pagar(id):
    db = get_db()
    form = PagoForm()
    if form.validate_on_submit():
        try:
            recibo = pagos_service.registrar_pago(
                db, db.client, id, 
                monto=form.monto.data, 
                user_id=current_user.id,
                nota=form.nota.data,
                medio=form.medio.data
            )
            flash(f"Pago registrado exitosamente. Comprobante: {recibo}", "success")
            return redirect(url_for("pagos.detalle", id=id))
        except pagos_service.PagoError as e:
            flash(str(e), "danger")
    return redirect(url_for("pagos.detalle", id=id))
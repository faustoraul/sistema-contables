from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import get_db
from app.services import compras_service
from app.forms.compra import CompraForm
from app.utils.decorators import permission_required

compras_bp = Blueprint("compras", __name__, url_prefix="/compras")

@compras_bp.route("/", methods=["GET"])
@permission_required("compras:view")
def list_():
    db = get_db()
    compras = list(db.compras.find().sort("fecha", -1))
    proveedores = {p["_id"]: p["nombre"] for p in db.proveedores.find()}
    return render_template("compras/list.html", compras=compras, proveedores=proveedores)

@compras_bp.route("/nueva", methods=["GET", "POST"])
@permission_required("compras:create")
def nueva():
    db = get_db()
    form = CompraForm()
    form.proveedor_id.choices = [(str(p["_id"]), p["nombre"]) for p in db.proveedores.find({"activo": True})]
    prods = list(db.productos.find({"activo": True}))
    for f in form.lineas:
        f.producto_id.choices = [(str(p["_id"]), f"{p['sku']} - {p['nombre']}") for p in prods]

    if form.validate_on_submit():
        lineas_input = []
        for f in form.lineas.entries:
            if f.producto_id.data:
                lineas_input.append({"producto_id": f.producto_id.data, "cantidad": f.cantidad.data, "costo_unitario": f.costo_unitario.data})
        try:
            cid = compras_service.crear_borrador(
                db, proveedor_id=form.proveedor_id.data, fecha=form.fecha.data,
                lineas_input=lineas_input, condicion_pago=form.condicion_pago.data,
                user_id=current_user.id, observaciones=form.observaciones.data
            )
            flash("Compra guardada como borrador.", "success")
            return redirect(url_for("compras.detalle", id=cid))
        except compras_service.CompraError as e:
            flash(str(e), "danger")
    return render_template("compras/form.html", form=form)

@compras_bp.route("/<id>", methods=["GET"])
@permission_required("compras:view")
def detalle(id):
    db = get_db()
    compra = db.compras.find_one({"_id": compras_service._oid(id)})
    if not compra:
        flash("Compra no encontrada.", "warning")
        return redirect(url_for("compras.list_"))
    proveedor = db.proveedores.find_one({"_id": compra["proveedor_id"]})
    return render_template("compras/detalle.html", compra=compra, proveedor=proveedor)

@compras_bp.route("/<id>/confirmar", methods=["POST"])
@permission_required("compras:edit")
def confirmar(id):
    db = get_db()
    try:
        compras_service.confirmar_compra(db, db.client, id, user_id=current_user.id)
        flash("Compra confirmada exitosamente. Inventario y contabilidad actualizados.", "success")
    except compras_service.CompraError as e:
        flash(str(e), "danger")
    return redirect(url_for("compras.detalle", id=id))
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import get_db
from app.services import inventario_service, productos_service
from app.forms.ajuste import AjusteForm
from app.utils.decorators import permission_required

inventario_bp = Blueprint("inventario", __name__, url_prefix="/inventario")

@inventario_bp.route("/ajuste/<id>", methods=["GET", "POST"])
@permission_required("inventario:edit")
def ajuste(id):
    db = get_db()
    prod = productos_service.get_producto(db, id)
    if not prod:
        flash("Producto no encontrado.", "warning")
        return redirect(url_for("productos.list_"))

    form = AjusteForm()
    if form.validate_on_submit():
        try:
            inventario_service.registrar_movimiento(
                db, producto_id=prod["_id"], tipo=form.tipo.data,
                cantidad=form.cantidad.data, costo_unitario=form.costo_unitario.data,
                referencia=form.referencia.data, user_id=current_user.id
            )
            flash("Ajuste procesado correctamente.", "success")
            return redirect(url_for("inventario.kardex", id=prod["_id"]))
        except inventario_service.InventarioError as e:
            flash(str(e), "danger")

    return render_template("inventario/ajuste_form.html", form=form, producto=prod)

@inventario_bp.route("/kardex/<id>", methods=["GET"])
@permission_required("inventario:view")
def kardex(id):
    db = get_db()
    prod = productos_service.get_producto(db, id)
    if not prod:
        flash("Producto no encontrado.", "warning")
        return redirect(url_for("productos.list_"))
    
    movs = inventario_service.get_kardex(db, prod["_id"])
    return render_template("inventario/kardex.html", producto=prod, movimientos=movs)
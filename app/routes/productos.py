from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import get_db
from app.services import productos_service, categorias_service
from app.forms.producto import ProductoForm
from app.utils.decorators import permission_required

productos_bp = Blueprint("productos", __name__, url_prefix="/inventario/productos")

@productos_bp.route("/", methods=["GET"])
@permission_required("inventario:view")
def list_():
    db = get_db()
    q = request.args.get("q") or None
    estado = request.args.get("estado") or "activos"
    prods = productos_service.listar_productos(db, q=q, estado=estado)
    cats = {c["_id"]: c["nombre"] for c in db.categorias_producto.find()}
    return render_template("productos/list.html", productos=prods, categorias=cats, filtros={"q": q or "", "estado": estado})

@productos_bp.route("/nuevo", methods=["GET", "POST"])
@permission_required("inventario:create")
def nuevo():
    db = get_db()
    form = ProductoForm()
    form.categoria_id.choices = [(str(c["_id"]), c["nombre"]) for c in categorias_service.listar_categorias(db)]
    
    if form.validate_on_submit():
        try:
            productos_service.create_producto(
                db, sku=form.sku.data, nombre=form.nombre.data, categoria_id=form.categoria_id.data,
                precio_venta=form.precio_venta.data, existencia=form.existencia.data, costo=form.costo.data,
                minimo=form.minimo.data, codigo_barras=form.codigo_barras.data, user_id=current_user.id
            )
            flash("Producto creado exitosamente.", "success")
            return redirect(url_for("productos.list_"))
        except productos_service.ProductoServiceError as e:
            flash(str(e), "danger")
    return render_template("productos/form.html", form=form, modo="crear")
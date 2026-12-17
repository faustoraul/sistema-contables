from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from app.extensions import get_db
from app.forms.proveedor import ProveedorForm
from app.services import proveedores_service
from app.utils.decorators import permission_required

proveedores_bp = Blueprint("proveedores", __name__, url_prefix="/proveedores")

@proveedores_bp.route("/", methods=["GET"])
@permission_required("proveedores:view")
def list_():
    db = get_db()
    q = request.args.get("q") or None
    estado = request.args.get("estado") or "todas"
    proveedores = proveedores_service.listar_proveedores(db, q=q, estado=estado)
    return render_template("proveedores/list.html", proveedores=proveedores, filtros={"q": q or "", "estado": estado})

@proveedores_bp.route("/nuevo", methods=["GET", "POST"])
@permission_required("proveedores:create")
def nuevo():
    db = get_db()
    form = ProveedorForm()
    if form.validate_on_submit():
        try:
            proveedores_service.create_proveedor(
                db, nombre=form.nombre.data, identificacion=form.identificacion.data,
                email=form.email.data, telefono=form.telefono.data,
                direccion=form.direccion.data, user_id=current_user.id
            )
            flash("Proveedor creado exitosamente.", "success")
            return redirect(url_for("proveedores.list_"))
        except proveedores_service.ProveedorServiceError as exc:
            flash(str(exc), "danger")
    return render_template("proveedores/form.html", form=form, modo="crear")

@proveedores_bp.route("/<id>/editar", methods=["GET", "POST"])
@permission_required("proveedores:edit")
def editar(id):
    db = get_db()
    proveedor = proveedores_service.get_proveedor_by_id(db, id)
    if proveedor is None:
        flash("Proveedor no encontrado.", "warning")
        return redirect(url_for("proveedores.list_"))
    form = ProveedorForm()
    if request.method == "GET":
        form.nombre.data = proveedor["nombre"]
        form.identificacion.data = proveedor.get("identificacion", "")
        form.email.data = proveedor.get("email", "")
        form.telefono.data = proveedor.get("telefono", "")
        form.direccion.data = proveedor.get("direccion", "")
    if form.validate_on_submit():
        try:
            proveedores_service.update_proveedor(
                db, id, nombre=form.nombre.data, identificacion=form.identificacion.data,
                email=form.email.data, telefono=form.telefono.data, direccion=form.direccion.data
            )
            flash("Proveedor actualizado.", "success")
            return redirect(url_for("proveedores.list_"))
        except proveedores_service.ProveedorServiceError as exc:
            flash(str(exc), "danger")
    return render_template("proveedores/form.html", form=form, modo="editar", proveedor=proveedor)

@proveedores_bp.route("/<id>/toggle", methods=["POST"])
@permission_required("proveedores:edit")
def toggle(id):
    db = get_db()
    try:
        estado = proveedores_service.toggle_proveedor(db, id)
        flash(f"Proveedor {'activado' if estado else 'desactivado'}.", "success")
    except proveedores_service.ProveedorServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("proveedores.list_"))
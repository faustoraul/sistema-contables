from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.extensions import get_db
from app.forms.cliente import ClienteForm
from app.services import clientes_service
from app.utils.decorators import permission_required

clientes_bp = Blueprint("clientes", __name__, url_prefix="/clientes")


@clientes_bp.route("/", methods=["GET"])
@permission_required("clientes:view")
def list_():
    db = get_db()
    q = request.args.get("q") or None
    estado = request.args.get("estado") or "todas"
    
    clientes = clientes_service.listar_clientes(db, q=q, estado=estado)
    return render_template(
        "clientes/list.html",
        clientes=clientes,
        filtros={"q": q or "", "estado": estado},
    )


@clientes_bp.route("/nuevo", methods=["GET", "POST"])
@permission_required("clientes:create")
def nuevo():
    db = get_db()
    form = ClienteForm()

    if form.validate_on_submit():
        try:
            clientes_service.create_cliente(
                db,
                nombre=form.nombre.data,
                identificacion=form.identificacion.data,
                email=form.email.data,
                telefono=form.telefono.data,
                direccion=form.direccion.data,
                limite_credito=form.limite_credito.data,
                dias_credito=form.dias_credito.data,
                user_id=current_user.id,
            )
            flash("Cliente creado exitosamente.", "success")
            return redirect(url_for("clientes.list_"))
        except clientes_service.ClienteServiceError as exc:
            flash(str(exc), "danger")

    return render_template("clientes/form.html", form=form, modo="crear")


@clientes_bp.route("/<id>/editar", methods=["GET", "POST"])
@permission_required("clientes:edit")
def editar(id):
    db = get_db()
    cliente = clientes_service.get_cliente_by_id(db, id)
    if cliente is None:
        flash("Cliente no encontrado.", "warning")
        return redirect(url_for("clientes.list_"))

    form = ClienteForm()
    if request.method == "GET":
        form.nombre.data = cliente["nombre"]
        form.identificacion.data = cliente.get("identificacion", "")
        form.email.data = cliente.get("email", "")
        form.telefono.data = cliente.get("telefono", "")
        form.direccion.data = cliente.get("direccion", "")
        form.limite_credito.data = cliente["limite_credito"].to_decimal()
        form.dias_credito.data = cliente.get("dias_credito", 0)

    if form.validate_on_submit():
        try:
            clientes_service.update_cliente(
                db,
                id,
                nombre=form.nombre.data,
                identificacion=form.identificacion.data,
                email=form.email.data,
                telefono=form.telefono.data,
                direccion=form.direccion.data,
                limite_credito=form.limite_credito.data,
                dias_credito=form.dias_credito.data,
            )
            flash("Cliente actualizado.", "success")
            return redirect(url_for("clientes.list_"))
        except clientes_service.ClienteServiceError as exc:
            flash(str(exc), "danger")

    return render_template("clientes/form.html", form=form, modo="editar", cliente=cliente)


@clientes_bp.route("/<id>/toggle", methods=["POST"])
@permission_required("clientes:edit")
def toggle(id):
    db = get_db()
    try:
        estado = clientes_service.toggle_cliente(db, id)
        flash(f"Cliente {'activado' if estado else 'desactivado'}.", "success")
    except clientes_service.ClienteServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("clientes.list_"))
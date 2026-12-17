from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.extensions import get_db
from app.forms.cuenta import CuentaCreateForm, CuentaEditForm
from app.services import cuentas_service
from app.utils.decorators import permission_required

cuentas_bp = Blueprint("cuentas", __name__, url_prefix="/contabilidad/cuentas")


@cuentas_bp.route("/", methods=["GET"])
@permission_required("contabilidad:view")
def list_():
    db = get_db()
    tipo = request.args.get("tipo") or None
    naturaleza = request.args.get("naturaleza") or None
    estado = request.args.get("estado") or "todas"
    q = request.args.get("q") or None

    cuentas = cuentas_service.listar_cuentas(
        db, tipo=tipo, naturaleza=naturaleza, estado=estado, q=q
    )
    return render_template(
        "cuentas/list.html",
        cuentas=cuentas,
        filtros={"tipo": tipo or "", "naturaleza": naturaleza or "",
                 "estado": estado, "q": q or ""},
    )


@cuentas_bp.route("/nueva", methods=["GET", "POST"])
@permission_required("contabilidad:create")
def nueva():
    db = get_db()
    form = CuentaCreateForm()
    if request.method == "GET":
        # Rellenar el código padre si viene como query (?padre=...)
        form.padre_codigo.data = request.args.get("padre", "")

    if form.validate_on_submit():
        try:
            cuentas_service.create_cuenta(
                db,
                codigo=form.codigo.data,
                nombre=form.nombre.data,
                tipo=form.tipo.data,
                naturaleza=form.naturaleza.data,
                padre_codigo=form.padre_codigo.data or None,
            )
            flash("Cuenta creada.", "success")
            return redirect(url_for("cuentas.list_"))
        except cuentas_service.CuentaServiceError as exc:
            flash(str(exc), "danger")

    return render_template("cuentas/form.html", form=form, modo="crear")


@cuentas_bp.route("/<codigo>/editar", methods=["GET", "POST"])
@permission_required("contabilidad:edit")
def editar(codigo):
    db = get_db()
    cuenta = cuentas_service.get_by_codigo(db, codigo)
    if cuenta is None:
        flash("Cuenta no encontrada.", "warning")
        return redirect(url_for("cuentas.list_"))

    form = CuentaEditForm()
    if request.method == "GET":
        form.nombre.data = cuenta["nombre"]
        form.naturaleza.data = cuenta["naturaleza"]

    if form.validate_on_submit():
        try:
            cuentas_service.update_cuenta(
                db, codigo, nombre=form.nombre.data,
                naturaleza=form.naturaleza.data,
            )
            flash("Cuenta actualizada.", "success")
            return redirect(url_for("cuentas.list_"))
        except cuentas_service.CuentaServiceError as exc:
            flash(str(exc), "danger")

    return render_template(
        "cuentas/form.html", form=form, modo="editar", cuenta=cuenta
    )


@cuentas_bp.route("/<codigo>/toggle", methods=["POST"])
@permission_required("contabilidad:edit")
def toggle(codigo):
    db = get_db()
    try:
        estado = cuentas_service.toggle_cuenta(db, codigo)
        flash(f"Cuenta {'activada' if estado else 'desactivada'}.", "success")
    except cuentas_service.CuentaServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("cuentas.list_"))
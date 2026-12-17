from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import login_required
from io import BytesIO

from app.extensions import get_db
from app.forms.empresa import EmpresaForm, ImpuestoForm
from app.services import empresa_service, impuestos_service
from app.utils.decorators import permission_required
from app.utils.money import to_decimal

empresa_bp = Blueprint("empresa", __name__, url_prefix="/empresa")


def _upload_dir() -> Path:
    p = Path(current_app.instance_path) / "uploads"
    p.mkdir(parents=True, exist_ok=True)
    return p


@empresa_bp.route("/", methods=["GET"])
@permission_required("empresa:view")
def view():
    db = get_db()
    empresa = empresa_service.get_empresa(db)
    impuestos = impuestos_service.list_impuestos(db)
    return render_template("empresa/view.html", empresa=empresa, impuestos=impuestos)


@empresa_bp.route("/editar", methods=["GET", "POST"])
@permission_required("empresa:edit")
def edit():
    db = get_db()
    empresa = empresa_service.get_empresa(db)
    form = EmpresaForm()

    if request.method == "GET" and empresa:
        form.nombre.data = empresa["nombre"]
        form.rnc.data = empresa["rnc"]
        form.direccion.data = empresa.get("direccion", "")
        form.telefono.data = empresa.get("telefono", "")
        form.email.data = empresa["email"]

    if form.validate_on_submit():
        try:
            empresa_service.save_empresa(
                db,
                nombre=form.nombre.data,
                rnc=form.rnc.data,
                direccion=form.direccion.data,
                telefono=form.telefono.data,
                email=form.email.data,
            )
            if form.logo.data and getattr(form.logo.data, "filename", ""):
                empresa_service.save_logo(
                    db, uploaded_file=form.logo.data, upload_dir=_upload_dir()
                )
            flash("Empresa actualizada.", "success")
            return redirect(url_for("empresa.view"))
        except empresa_service.EmpresaServiceError as exc:
            flash(str(exc), "danger")

    return render_template("empresa/edit.html", form=form, empresa=empresa)


@empresa_bp.route("/logo")
@login_required
def logo():
    db = get_db()
    data, mime = empresa_service.read_logo(db, _upload_dir())
    if data is None:
        return ("", 404)
    return send_file(BytesIO(data), mimetype=mime, max_age=0)


@empresa_bp.route("/impuestos", methods=["GET"])
@permission_required("empresa:view")
def impuestos_list():
    db = get_db()
    impuestos = impuestos_service.list_impuestos(db)
    return render_template("empresa/impuestos_list.html", impuestos=impuestos)


@empresa_bp.route("/impuestos/nuevo", methods=["GET", "POST"])
@permission_required("empresa:edit")
def impuesto_nuevo():
    db = get_db()
    form = ImpuestoForm()
    if form.validate_on_submit():
        try:
            impuestos_service.create_impuesto(
                db,
                codigo=form.codigo.data,
                nombre=form.nombre.data,
                tasa=to_decimal(form.tasa.data),
            )
            flash("Impuesto creado.", "success")
            return redirect(url_for("empresa.impuestos_list"))
        except impuestos_service.ImpuestoServiceError as exc:
            flash(str(exc), "danger")
    return render_template("empresa/impuestos_form.html", form=form, es_nuevo=True)


@empresa_bp.route("/impuestos/<id>/editar", methods=["GET", "POST"])
@permission_required("empresa:edit")
def impuesto_editar(id):
    db = get_db()
    impuesto = impuestos_service.get_impuesto_by_id(db, id)
    if impuesto is None:
        flash("Impuesto no encontrado.", "warning")
        return redirect(url_for("empresa.impuestos_list"))

    form = ImpuestoForm()
    if request.method == "GET":
        form.codigo.data = impuesto["codigo"]
        form.nombre.data = impuesto["nombre"]
        form.tasa.data = str(impuesto["tasa"].to_decimal())

    if form.validate_on_submit():
        try:
            impuestos_service.update_impuesto(
                db,
                id,
                nombre=form.nombre.data,
                tasa=to_decimal(form.tasa.data),
            )
            flash("Impuesto actualizado.", "success")
            return redirect(url_for("empresa.impuestos_list"))
        except impuestos_service.ImpuestoServiceError as exc:
            flash(str(exc), "danger")

    return render_template(
        "empresa/impuestos_form.html", form=form, es_nuevo=False, impuesto=impuesto
    )


@empresa_bp.route("/impuestos/<id>/toggle", methods=["POST"])
@permission_required("empresa:edit")
def impuesto_toggle(id):
    db = get_db()
    try:
        impuestos_service.toggle_impuesto(db, id)
        flash("Estado del impuesto actualizado.", "success")
    except impuestos_service.ImpuestoServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("empresa.impuestos_list"))
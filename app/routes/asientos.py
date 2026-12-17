from datetime import datetime

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user

from app.extensions import get_db
from app.forms.asiento import AsientoForm
from app.services import asientos_service
from app.utils.decorators import permission_required

asientos_bp = Blueprint("asientos", __name__, url_prefix="/contabilidad/asientos")


def _pdate(s):
    return datetime.fromisoformat(s) if s else None


@asientos_bp.route("/", methods=["GET"])
@permission_required("contabilidad:view")
def list_():
    db = get_db()
    desde = request.args.get("desde") or None
    hasta = request.args.get("hasta") or None
    cuenta = request.args.get("cuenta") or None
    ref = request.args.get("referencia") or None
    estado = request.args.get("estado") or None

    asientos = asientos_service.listar_asientos(
        db,
        desde=_pdate(desde),
        hasta=_pdate(hasta),
        cuenta_codigo=cuenta,
        referencia=ref,
        estado=estado,
    )
    return render_template(
        "asientos/list.html",
        asientos=asientos,
        filtros={
            "desde": desde or "",
            "hasta": hasta or "",
            "cuenta": cuenta or "",
            "referencia": ref or "",
            "estado": estado or "",
        },
    )


@asientos_bp.route("/nuevo", methods=["GET", "POST"])
@permission_required("contabilidad:create")
def nuevo():
    db = get_db()
    form = AsientoForm()

    if form.validate_on_submit():
        lineas = [
            {
                "cuenta_codigo": f.cuenta_codigo.data or "",
                "descripcion": f.descripcion.data or "",
                "debe": f.debe.data or 0,
                "haber": f.haber.data or 0,
            }
            for f in form.lineas.entries
        ]
        try:
            asiento = asientos_service.create_asiento(
                db,
                db.client,
                fecha=form.fecha.data,
                descripcion=form.descripcion.data,
                referencia=form.referencia.data or "",
                lineas=lineas,
                user_id=current_user.id,
            )
            flash(f"Asiento {asiento['numero']} registrado.", "success")
            return redirect(
                url_for("asientos.detalle", asiento_id=asiento["_id"])
            )
        except asientos_service.AsientoError as exc:
            flash(str(exc), "danger")

    cuentas = list(db.cuentas.find({"activa": True}).sort("codigo", 1))
    return render_template("asientos/form.html", form=form, cuentas=cuentas)


@asientos_bp.route("/<asiento_id>", methods=["GET"])
@permission_required("contabilidad:view")
def detalle(asiento_id):
    db = get_db()
    asiento = asientos_service.get_by_id(db, asiento_id)
    if asiento is None:
        flash("Asiento no encontrado.", "warning")
        return redirect(url_for("asientos.list_"))
    return render_template("asientos/detail.html", asiento=asiento)


@asientos_bp.route("/<asiento_id>/revertir", methods=["POST"])
@permission_required("contabilidad:void")
def revertir(asiento_id):
    db = get_db()
    motivo = (request.form.get("motivo") or "").strip()
    try:
        nuevo = asientos_service.reverse_asiento(
            db,
            db.client,
            asiento_id,
            user_id=current_user.id,
            motivo=motivo,
        )
        flash(f"Reversión {nuevo['numero']} creada.", "success")
        return redirect(url_for("asientos.detalle", asiento_id=nuevo["_id"]))
    except asientos_service.AsientoError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("asientos.detalle", asiento_id=asiento_id))
from datetime import date
from flask import Blueprint, render_template, request
from app.extensions import get_db
from app.services import mayor_service
from app.utils.decorators import permission_required

mayor_bp = Blueprint("mayor", __name__, url_prefix="/contabilidad/mayor")

@mayor_bp.route("/", methods=["GET"])
@permission_required("contabilidad:view")
def list_():
    db = get_db()
    cuenta_codigo = request.args.get("cuenta") or None
    desde = request.args.get("desde") or None
    hasta = request.args.get("hasta") or None

    if desde is None and hasta is None:
        hoy = date.today()
        desde = hoy.replace(month=1, day=1).isoformat()
        hasta = hoy.isoformat()

    cuentas = list(db.cuentas.find({}, {"codigo": 1, "nombre": 1, "tipo": 1, "naturaleza": 1}).sort("codigo", 1))
    data = None
    error = None
    if cuenta_codigo:
        try:
            data = mayor_service.get_mayor(db, cuenta_codigo, desde=desde, hasta=hasta)
        except mayor_service.MayorError as exc:
            error = str(exc)

    return render_template(
        "mayor/list.html",
        cuentas=cuentas, data=data, error=error,
        filtros={"cuenta": cuenta_codigo or "", "desde": desde or "", "hasta": hasta or ""},
    )
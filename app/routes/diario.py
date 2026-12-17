from datetime import date

from flask import Blueprint, render_template, request

from app.extensions import get_db
from app.services import diario_service
from app.utils.decorators import permission_required

diario_bp = Blueprint("diario", __name__, url_prefix="/contabilidad/diario")


def _default_month_range() -> tuple[str, str]:
    today = date.today()
    first = today.replace(day=1)
    return first.isoformat(), today.isoformat()


@diario_bp.route("/", methods=["GET"])
@permission_required("contabilidad:view")
def list_():
    db = get_db()
    desde = request.args.get("desde")
    hasta = request.args.get("hasta")
    cuenta = request.args.get("cuenta") or None
    ref = request.args.get("referencia") or None
    estado = request.args.get("estado") or None

    # En el primer acceso precargamos el mes en curso; si el usuario
    # envía el formulario con fechas vacías, se muestran todos los datos.
    if desde is None and hasta is None:
        desde, hasta = _default_month_range()

    try:
        data = diario_service.get_diario(
            db,
            desde=desde,
            hasta=hasta,
            cuenta_codigo=cuenta,
            referencia=ref,
            estado=estado,
        )
    except diario_service.DiarioError as exc:
        data = {
            "movimientos": [],
            "total_debe": 0,
            "total_haber": 0,
            "cuadrado": True,
            "limit": 500,
            "truncado": False,
            "error": str(exc),
        }

    cuentas = list(db.cuentas.find({}, {"codigo": 1, "nombre": 1}).sort("codigo", 1))
    return render_template(
        "diario/list.html",
        data=data,
        cuentas=cuentas,
        filtros={
            "desde": desde or "",
            "hasta": hasta or "",
            "cuenta": cuenta or "",
            "referencia": ref or "",
            "estado": estado or "",
        },
    )
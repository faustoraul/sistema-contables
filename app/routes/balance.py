from datetime import date

from flask import Blueprint, render_template, request

from app.extensions import get_db
from app.services import balance_service
from app.utils.decorators import permission_required

balance_bp = Blueprint("balance", __name__, url_prefix="/contabilidad/balance")


def _default_month_range() -> tuple[str, str]:
    today = date.today()
    first = today.replace(day=1)
    return first.isoformat(), today.isoformat()


@balance_bp.route("/", methods=["GET"])
@permission_required("contabilidad:view")
def list_():
    db = get_db()
    desde = request.args.get("desde")
    hasta = request.args.get("hasta")

    # Default: mes actual
    if desde is None and hasta is None:
        desde, hasta = _default_month_range()

    data = None
    error = None
    try:
        data = balance_service.get_balance_comprobacion(
            db, desde=desde, hasta=hasta
        )
    except balance_service.BalanceError as exc:
        error = str(exc)

    return render_template(
        "balance/list.html",
        data=data,
        error=error,
        filtros={"desde": desde or "", "hasta": hasta or ""},
    )
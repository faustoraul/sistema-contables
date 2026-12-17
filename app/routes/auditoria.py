from flask import Blueprint, render_template, request

from app.extensions import get_db
from app.services import auditoria_service
from app.utils.decorators import permission_required

# DEFINICIÓN DEL BLUEPRINT
auditoria_bp = Blueprint("auditoria", __name__, url_prefix="/auditoria")


@auditoria_bp.route("/", methods=["GET"])
@permission_required("auditoria:view")
def list_():
    db = get_db()
    modulo = request.args.get("modulo") or None
    accion = request.args.get("accion") or None
    usuario = request.args.get("usuario") or None
    desde = request.args.get("desde") or None
    hasta = request.args.get("hasta") or None
    q = request.args.get("q") or None

    eventos = auditoria_service.listar_eventos(
        db,
        modulo=modulo,
        accion=accion,
        usuario_id=usuario,
        desde=desde,
        hasta=hasta,
        q=q,
    )

    return render_template(
        "auditoria/list.html",
        eventos=eventos,
        filtros={
            "modulo": modulo or "",
            "accion": accion or "",
            "usuario": usuario or "",
            "desde": desde or "",
            "hasta": hasta or "",
            "q": q or "",
        },
    )
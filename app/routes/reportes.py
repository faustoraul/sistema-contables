from datetime import date
from flask import Blueprint, render_template, request, flash
from app.extensions import get_db
from app.services import reportes_service
from app.utils.decorators import permission_required

reportes_bp = Blueprint("reportes", __name__, url_prefix="/reportes")

@reportes_bp.route("/estado-resultados", methods=["GET"])
@permission_required("informes:view")
def estado_resultados():
    db = get_db()
    hoy = date.today()
    desde = request.args.get("desde") or hoy.replace(day=1).isoformat()
    hasta = request.args.get("hasta") or hoy.isoformat()
    data = reportes_service.generar_estado_resultados(db, desde_str=desde, hasta_str=hasta)
    return render_template("reportes/estado_resultados.html", data=data, filtros={"desde": desde, "hasta": hasta})

@reportes_bp.route("/balance-general", methods=["GET"])
@permission_required("informes:view")
def balance_general():
    db = get_db()
    hoy = date.today()
    hasta = request.args.get("hasta") or hoy.isoformat()
    data = reportes_service.generar_balance_general(db, hasta_str=hasta)
    return render_template("reportes/balance_general.html", data=data, filtros={"hasta": hasta})

@reportes_bp.route("/ventas", methods=["GET"])
@permission_required("informes:view")
def ventas():
    db = get_db()
    hoy = date.today()
    desde = request.args.get("desde") or hoy.replace(day=1).isoformat()
    hasta = request.args.get("hasta") or hoy.isoformat()
    data = reportes_service.generar_reporte_ventas(db, desde_str=desde, hasta_str=hasta)
    for f in data["facturas"]:
        cli = db.clientes.find_one({"_id": f["cliente_id"]})
        f["cliente_nombre"] = cli["nombre"] if cli else "—"
    return render_template("reportes/ventas.html", data=data, filtros={"desde": desde, "hasta": hasta})

@reportes_bp.route("/ventas/exportar", methods=["GET"])
@permission_required("informes:export")
def ventas_exportar():
    db = get_db()
    hoy = date.today()
    desde = request.args.get("desde") or hoy.replace(day=1).isoformat()
    hasta = request.args.get("hasta") or hoy.isoformat()
    return reportes_service.exportar_ventas_csv(db, desde, hasta)

@reportes_bp.route("/compras", methods=["GET"])
@permission_required("informes:view")
def compras():
    db = get_db()
    hoy = date.today()
    desde = request.args.get("desde") or hoy.replace(day=1).isoformat()
    hasta = request.args.get("hasta") or hoy.isoformat()
    data = reportes_service.generar_reporte_compras(db, desde_str=desde, hasta_str=hasta)
    for c in data["compras"]:
        prov = db.proveedores.find_one({"_id": c["proveedor_id"]})
        c["proveedor_nombre"] = prov["nombre"] if prov else "—"
    return render_template("reportes/compras.html", data=data, filtros={"desde": desde, "hasta": hasta})

@reportes_bp.route("/compras/exportar", methods=["GET"])
@permission_required("informes:export")
def compras_exportar():
    db = get_db()
    hoy = date.today()
    desde = request.args.get("desde") or hoy.replace(day=1).isoformat()
    hasta = request.args.get("hasta") or hoy.isoformat()
    return reportes_service.exportar_compras_csv(db, desde, hasta)

@reportes_bp.route("/inventario", methods=["GET"])
@permission_required("informes:view")
def inventario():
    db = get_db()
    data = reportes_service.generar_reporte_inventario(db)
    for p in data["productos"]:
        cat = db.categorias_producto.find_one({"_id": p["categoria_id"]})
        p["categoria_nombre"] = cat["nombre"] if cat else "—"
    return render_template("reportes/inventario.html", data=data)
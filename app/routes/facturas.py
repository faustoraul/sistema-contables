from flask import Blueprint, render_template, redirect, url_for, flash, request, make_response
from flask_login import current_user
from app.extensions import get_db
from app.services import facturas_service
from app.forms.factura import FacturaForm
from app.utils.decorators import permission_required
from weasyprint import HTML

facturas_bp = Blueprint("facturas", __name__, url_prefix="/facturas")

@facturas_bp.route("/", methods=["GET"])
@permission_required("facturacion:view")
def list_():
    db = get_db()
    estado = request.args.get("estado") or "todas"
    facturas = facturas_service.listar_facturas(db, estado=estado)
    
    clientes = {c["_id"]: c["nombre"] for c in db.clientes.find()}
    return render_template("facturas/list.html", facturas=facturas, clientes=clientes, filtros={"estado": estado})

@facturas_bp.route("/nueva", methods=["GET", "POST"])
@permission_required("facturacion:create")
def nueva():
    db = get_db()
    form = FacturaForm()
    
    # Poblar dropdowns
    form.cliente_id.choices = [(str(c["_id"]), c["nombre"]) for c in db.clientes.find({"activo": True})]
    prods = list(db.productos.find({"activo": True}))
    
    for f in form.lineas:
        f.producto_id.choices = [(str(p["_id"]), f"{p['sku']} - {p['nombre']}") for p in prods]

    if form.validate_on_submit():
        lineas_input = []
        for f in form.lineas.entries:
            if f.producto_id.data:
                lineas_input.append({
                    "producto_id": f.producto_id.data,
                    "cantidad": f.cantidad.data,
                    "precio_unitario": f.precio_unitario.data,
                    "descuento_pct": f.descuento_pct.data or 0,
                })
        try:
            fid = facturas_service.crear_borrador(
                db, cliente_id=form.cliente_id.data, fecha=form.fecha.data,
                lineas_input=lineas_input, user_id=current_user.id,
                observaciones=form.observaciones.data
            )
            flash("Factura guardada como borrador.", "success")
            return redirect(url_for("facturas.detalle", id=fid))
        except facturas_service.FacturaError as e:
            flash(str(e), "danger")

    return render_template("facturas/form.html", form=form)

@facturas_bp.route("/<id>", methods=["GET"])
@permission_required("facturacion:view")
def detalle(id):
    db = get_db()
    factura = facturas_service.get_factura(db, id)
    if not factura:
        flash("Factura no encontrada.", "warning")
        return redirect(url_for("facturas.list_"))
    
    cliente = db.clientes.find_one({"_id": factura["cliente_id"]})
    empresa = db.empresa.find_one()
    
    return render_template("facturas/detalle.html", factura=factura, cliente=cliente, empresa=empresa)

@facturas_bp.route("/<id>/pdf", methods=["GET"])
@permission_required("facturacion:print")
def pdf(id):
    db = get_db()
    factura = facturas_service.get_factura(db, id)
    if not factura:
        return "No encontrada", 404
        
    cliente = db.clientes.find_one({"_id": factura["cliente_id"]})
    empresa = db.empresa.find_one()
    
    html_content = render_template("facturas/pdf_template.html", factura=factura, cliente=cliente, empresa=empresa)
    pdf_bytes = HTML(string=html_content).write_pdf()
    
    response = make_response(pdf_bytes)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename={factura["numero"]}.pdf'
    return response

@facturas_bp.route("/<id>/confirmar", methods=["POST"])
@permission_required("facturacion:edit")
def confirmar(id):
    db = get_db()
    try:
        facturas_service.confirmar_factura(db, db.client, id, user_id=current_user.id)
        flash("Factura confirmada exitosamente. Contabilidad y stock actualizados.", "success")
    except facturas_service.FacturaError as e:
        flash(str(e), "danger")
    return redirect(url_for("facturas.detalle", id=id))
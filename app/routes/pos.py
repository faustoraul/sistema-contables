import json
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import current_user
from bson import ObjectId

from app.extensions import get_db
from app.services import pos_service, caja_service
from app.forms.pos import POSForm
from app.utils.decorators import permission_required

pos_bp = Blueprint("pos", __name__, url_prefix="/pos")


@pos_bp.route("/", methods=["GET"])
@permission_required("pos:view")
def index():
    db = get_db()
    
    turno = caja_service.obtener_turno_abierto(db)
    if not turno:
        flash("Debes aperturar una caja para usar el POS.", "warning")
        return redirect(url_for("caja.index"))

    form = POSForm()
    clientes = list(db.clientes.find({"activo": True}).sort("nombre", 1))
    if not clientes:
        flash("Debes registrar al menos un cliente para poder facturar en el POS.", "warning")
        return redirect(url_for("clientes.nuevo"))

    form.cliente_id.choices = [(str(c["_id"]), c["nombre"]) for c in clientes]
    return render_template("pos/index.html", form=form, turno=turno)


@pos_bp.route("/api/buscar", methods=["GET"])
@permission_required("pos:view")
def api_buscar_productos():
    db = get_db()
    q = request.args.get("q", "").strip()
    
    if not q or len(q) < 2:
        return jsonify([])
    
    productos = db.productos.find({
        "activo": True,
        "$or": [
            {"nombre": {"$regex": q, "$options": "i"}},
            {"sku": {"$regex": q, "$options": "i"}},
            {"codigo_barras": q}
        ]
    }).limit(15)

    resultados = []
    for p in productos:
        resultados.append({
            "id": str(p["_id"]),
            "sku": p["sku"],
            "nombre": p["nombre"],
            "precio": float(p["precio_venta"].to_decimal()),
            "existencia": float(p["existencia"].to_decimal())
        })
        
    return jsonify(resultados)


@pos_bp.route("/cobrar", methods=["POST"])
@permission_required("pos:create")
def cobrar():
    db = get_db()
    
    # Leer el JSON enviado desde fetch
    data = request.get_json()
    if not data:
        return jsonify({"error": "No se recibieron datos válidos."}), 400

    try:
        carrito = data.get("carrito", [])
        if not carrito:
            return jsonify({"error": "El carrito está vacío."}), 400

        lineas_input = []
        for item in carrito:
            lineas_input.append({
                "producto_id": item["id"],
                "cantidad": item["cantidad"],
                "precio_unitario": item["precio"],
                "descuento_pct": item.get("descuento", 0)
            })

        factura_id = pos_service.procesar_venta_pos(
            db, db.client,
            cliente_id=data.get("cliente_id"),
            lineas=lineas_input,
            user_id=current_user.id
        )
        
        return jsonify({
            "success": True, 
            "redirect": url_for("facturas.detalle", id=factura_id)
        })

    except pos_service.POSError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error interno: {str(e)}"}), 500
from flask import Blueprint, render_template, redirect, url_for, flash, request
from app.extensions import get_db
from app.services import categorias_service, impuestos_service
from app.forms.categoria import CategoriaForm
from app.utils.decorators import permission_required

categorias_bp = Blueprint("categorias", __name__, url_prefix="/inventario/categorias")

@categorias_bp.route("/", methods=["GET"])
@permission_required("inventario:view")
def list_():
    db = get_db()
    cats = categorias_service.listar_categorias(db)
    impuestos = {i["_id"]: i for i in db.impuestos.find()}
    return render_template("categorias/list.html", categorias=cats, impuestos=impuestos)

@categorias_bp.route("/nueva", methods=["GET", "POST"])
@permission_required("inventario:create")
def nueva():
    db = get_db()
    form = CategoriaForm()
    form.impuesto_id.choices = [(str(i["_id"]), i["nombre"]) for i in impuestos_service.list_impuestos(db, solo_activos=True)]
    
    if form.validate_on_submit():
        try:
            categorias_service.create_categoria(db, nombre=form.nombre.data, impuesto_id=form.impuesto_id.data)
            flash("Categoría creada.", "success")
            return redirect(url_for("categorias.list_"))
        except categorias_service.CategoriaServiceError as e:
            flash(str(e), "danger")
    return render_template("categorias/form.html", form=form, modo="crear")
from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, DecimalField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Optional

class ProductoForm(FlaskForm):
    sku = StringField("SKU", validators=[DataRequired()])
    nombre = StringField("Nombre", validators=[DataRequired()])
    categoria_id = SelectField("Categoría", coerce=str, validators=[DataRequired()])
    codigo_barras = StringField("Código de Barras", validators=[Optional()])
    precio_venta = DecimalField("Precio Venta", places=2, validators=[DataRequired(), NumberRange(min=0)])
    existencia = DecimalField("Existencia Inicial", places=2, default=0, validators=[DataRequired(), NumberRange(min=0)])
    costo = DecimalField("Costo Inicial", places=2, default=0, validators=[DataRequired(), NumberRange(min=0)])
    minimo = DecimalField("Stock Mínimo", places=2, default=0, validators=[DataRequired(), NumberRange(min=0)])
    submit = SubmitField("Guardar")
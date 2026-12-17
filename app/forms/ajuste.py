from flask_wtf import FlaskForm
from wtforms import SelectField, DecimalField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange

class AjusteForm(FlaskForm):
    tipo = SelectField("Tipo", choices=[
        ("entrada", "Entrada (+ Stock)"),
        ("salida", "Salida / Merma (- Stock)")
    ], validators=[DataRequired()])
    cantidad = DecimalField("Cantidad", places=2, validators=[DataRequired(), NumberRange(min=0.01)])
    costo_unitario = DecimalField("Costo Unitario (solo entradas)", places=2, default=0, validators=[NumberRange(min=0)])
    referencia = StringField("Motivo / Referencia")
    submit = SubmitField("Procesar Ajuste")
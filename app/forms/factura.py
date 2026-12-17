from datetime import date
from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, FieldList, FormField, DecimalField
from wtforms.validators import DataRequired, NumberRange, Optional

class FacturaLineaForm(FlaskForm):
    class Meta:
        csrf = False
    producto_id = SelectField("Producto", coerce=str, validators=[DataRequired()])
    cantidad = DecimalField("Cant.", places=2, default=1, validators=[DataRequired(), NumberRange(min=0.01)])
    precio_unitario = DecimalField("Precio", places=2, validators=[DataRequired(), NumberRange(min=0)])
    descuento_pct = DecimalField("Desc %", places=2, default=0, validators=[NumberRange(min=0, max=100)])

class FacturaForm(FlaskForm):
    cliente_id = SelectField("Cliente", coerce=str, validators=[DataRequired()])
    fecha = DateField("Fecha", default=date.today, validators=[DataRequired()])
    observaciones = StringField("Observaciones", validators=[Optional()])
    lineas = FieldList(FormField(FacturaLineaForm), min_entries=1, max_entries=20)
    submit = SubmitField("Guardar Borrador")
    # ... (imports iguales)
class FacturaForm(FlaskForm):
    cliente_id = SelectField("Cliente", coerce=str, validators=[DataRequired()])
    fecha = DateField("Fecha", default=date.today, validators=[DataRequired()])
    condicion_pago = SelectField("Condición", choices=[
        ("contado", "Contado"), ("credito", "Crédito")
    ], validators=[DataRequired()])
    observaciones = StringField("Observaciones", validators=[Optional()])
    lineas = FieldList(FormField(FacturaLineaForm), min_entries=1, max_entries=20)
    submit = SubmitField("Guardar Borrador")
from datetime import date
from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, FieldList, FormField, DecimalField
from wtforms.validators import DataRequired, NumberRange, Optional

class CompraLineaForm(FlaskForm):
    class Meta:
        csrf = False
    producto_id = SelectField("Producto", coerce=str, validators=[DataRequired()])
    cantidad = DecimalField("Cant.", places=2, default=1, validators=[DataRequired(), NumberRange(min=0.01)])
    costo_unitario = DecimalField("Costo", places=2, validators=[DataRequired(), NumberRange(min=0)])

class CompraForm(FlaskForm):
    proveedor_id = SelectField("Proveedor", coerce=str, validators=[DataRequired()])
    fecha = DateField("Fecha", default=date.today, validators=[DataRequired()])
    condicion_pago = SelectField("Condición", choices=[("contado", "Contado"), ("credito", "Crédito")], validators=[DataRequired()])
    observaciones = StringField("Observaciones", validators=[Optional()])
    lineas = FieldList(FormField(CompraLineaForm), min_entries=1, max_entries=20)
    submit = SubmitField("Guardar Borrador")
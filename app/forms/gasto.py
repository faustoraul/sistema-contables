from datetime import date
from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, DecimalField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Length

class GastoForm(FlaskForm):
    fecha = DateField("Fecha", default=date.today, validators=[DataRequired()])
    cuenta_gasto_id = SelectField("Cuenta de Gasto", coerce=str, validators=[DataRequired()])
    monto = DecimalField("Monto", places=2, validators=[DataRequired(), NumberRange(min=0.01)])
    concepto = StringField("Concepto / Descripción", validators=[DataRequired(), Length(max=200)])
    medio_pago = SelectField("Pagado con", choices=[("caja", "Caja"), ("banco", "Banco")], validators=[DataRequired()])
    submit = SubmitField("Registrar Gasto")
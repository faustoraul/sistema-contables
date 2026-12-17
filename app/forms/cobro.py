from flask_wtf import FlaskForm
from wtforms import DecimalField, StringField, SelectField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Optional, Length

class CobroForm(FlaskForm):
    monto = DecimalField("Monto a Abonar", places=2, validators=[DataRequired(), NumberRange(min=0.01)])
    medio = SelectField("Medio de Pago", choices=[("caja", "Caja"), ("banco", "Banco")], validators=[DataRequired()])
    nota = StringField("Nota / Referencia", validators=[Optional(), Length(max=200)])
    submit = SubmitField("Registrar Abono")
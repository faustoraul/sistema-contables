from flask_wtf import FlaskForm
from wtforms import DecimalField, IntegerField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class ClienteForm(FlaskForm):
    nombre = StringField("Nombre / Razón Social", validators=[DataRequired(), Length(max=150)])
    identificacion = StringField("RNC / Cédula", validators=[Optional(), Length(max=20)])
    email = StringField("Correo", validators=[Optional(), Length(max=120)])
    telefono = StringField("Teléfono", validators=[Optional(), Length(max=30)])
    direccion = StringField("Dirección", validators=[Optional(), Length(max=200)])
    limite_credito = DecimalField(
        "Límite de Crédito", places=2, default=0.00,
        validators=[DataRequired(), NumberRange(min=0)]
    )
    dias_credito = IntegerField(
        "Días de Crédito", default=0,
        validators=[DataRequired(), NumberRange(min=0, max=365)]
    )
    submit = SubmitField("Guardar")
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length, Optional


class ProveedorForm(FlaskForm):
    nombre = StringField("Nombre / Razón Social", validators=[DataRequired(), Length(max=150)])
    identificacion = StringField("RNC", validators=[Optional(), Length(max=20)])
    email = StringField("Correo", validators=[Optional(), Length(max=120)])
    telefono = StringField("Teléfono", validators=[Optional(), Length(max=30)])
    direccion = StringField("Dirección", validators=[Optional(), Length(max=200)])
    submit = SubmitField("Guardar")
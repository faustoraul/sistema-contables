from flask_wtf import FlaskForm
from wtforms import DecimalField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Optional, Length

class AperturaForm(FlaskForm):
    fondo_inicial = DecimalField("Fondo Inicial (Efectivo)", places=2, validators=[DataRequired(), NumberRange(min=0.01)])
    notas = StringField("Notas", validators=[Optional(), Length(max=200)])
    submit = SubmitField("Abrir Caja")

class CierreForm(FlaskForm):
    efectivo_contado = DecimalField("Efectivo Contado (Arqueo)", places=2, validators=[DataRequired(), NumberRange(min=0)])
    notas = StringField("Notas", validators=[Optional(), Length(max=200)])
    submit = SubmitField("Cerrar Caja y Generar Arqueo")
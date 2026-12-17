from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, Optional

from app.models.cuenta import NATURALEZAS, TIPOS


TIPOS_CHOICES = [(t, t.capitalize()) for t in TIPOS]
NATURALEZAS_CHOICES = [(n, n.capitalize()) for n in NATURALEZAS]


class CuentaCreateForm(FlaskForm):
    codigo = StringField(
        "Código", validators=[DataRequired(), Length(min=1, max=20)]
    )
    nombre = StringField(
        "Nombre", validators=[DataRequired(), Length(max=120)]
    )
    tipo = SelectField("Tipo", choices=TIPOS_CHOICES, validators=[DataRequired()])
    naturaleza = SelectField(
        "Naturaleza",
        choices=NATURALEZAS_CHOICES,
        validators=[DataRequired()],
    )
    padre_codigo = StringField(
        "Código del padre (opcional)",
        validators=[Optional(), Length(max=20)],
    )
    submit = SubmitField("Crear cuenta")


class CuentaEditForm(FlaskForm):
    nombre = StringField(
        "Nombre", validators=[DataRequired(), Length(max=120)]
    )
    naturaleza = SelectField(
        "Naturaleza",
        choices=NATURALEZAS_CHOICES,
        validators=[DataRequired()],
    )
    submit = SubmitField("Guardar cambios")
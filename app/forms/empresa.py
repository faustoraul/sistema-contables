from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileSize
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Optional


class EmpresaForm(FlaskForm):
    nombre = StringField("Nombre", validators=[DataRequired(), Length(max=200)])
    rnc = StringField("RNC", validators=[DataRequired(), Length(min=9, max=13)])
    direccion = StringField("Dirección", validators=[Optional(), Length(max=300)])
    telefono = StringField("Teléfono", validators=[Optional(), Length(max=40)])
    email = StringField("Correo", validators=[DataRequired(), Email(), Length(max=120)])
    logo = FileField(
        "Logo",
        validators=[
            Optional(),
            FileAllowed(["png", "jpg", "jpeg", "webp"], "Solo PNG, JPG o WEBP"),
            FileSize(max_size=2 * 1024 * 1024, message="Máximo 2 MB"),
        ],
    )
    submit = SubmitField("Guardar")


class ImpuestoForm(FlaskForm):
    codigo = StringField("Código", validators=[DataRequired(), Length(min=2, max=20)])
    nombre = StringField("Nombre", validators=[DataRequired(), Length(max=120)])
    tasa = StringField(
        "Tasa (fracción: 0.18 = 18%)",
        validators=[DataRequired(), Length(max=10)],
    )
    submit = SubmitField("Guardar")
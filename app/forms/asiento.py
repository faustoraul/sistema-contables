from datetime import date

from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, FieldList, FormField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, Optional


class AsientoLineaForm(FlaskForm):
    class Meta:
        csrf = False  # solo el form padre lleva CSRF

    cuenta_codigo = StringField("Cuenta", validators=[Optional(), Length(max=20)])
    descripcion = StringField("Concepto", validators=[Optional(), Length(max=200)])
    debe = DecimalField("Debe", places=2, default=0, validators=[Optional()])
    haber = DecimalField("Haber", places=2, default=0, validators=[Optional()])


class AsientoForm(FlaskForm):
    fecha = DateField("Fecha", default=date.today, validators=[DataRequired()])
    descripcion = StringField(
        "Descripción", validators=[DataRequired(), Length(max=300)]
    )
    referencia = StringField("Referencia", validators=[Optional(), Length(max=80)])
    lineas = FieldList(FormField(AsientoLineaForm), min_entries=4, max_entries=10)
    submit = SubmitField("Registrar asiento")
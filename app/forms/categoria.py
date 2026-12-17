from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, SubmitField
from wtforms.validators import DataRequired

class CategoriaForm(FlaskForm):
    nombre = StringField("Nombre", validators=[DataRequired()])
    impuesto_id = SelectField("Impuesto", coerce=str, validators=[DataRequired()])
    submit = SubmitField("Guardar")
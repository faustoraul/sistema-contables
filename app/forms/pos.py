from flask_wtf import FlaskForm
from wtforms import SelectField, SubmitField, HiddenField
from wtforms.validators import DataRequired

class POSForm(FlaskForm):
    # Usamos un HiddenField para enviar el JSON del carrito
    carrito_json = HiddenField(validators=[DataRequired()])
    cliente_id = SelectField("Cliente", coerce=str, validators=[DataRequired()])
    submit = SubmitField("Cobrar")
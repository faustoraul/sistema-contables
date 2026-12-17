import click
from flask import current_app
from flask.cli import with_appcontext

from migrations.runner import apply_all


@click.command("migrate")
@with_appcontext
def migrate_cmd():
    """Aplica las migraciones pendientes de MongoDB."""
    db = current_app.extensions["mongo_db"]
    logger = current_app.logger
    apply_all(db, logger)
    click.echo("Migraciones aplicadas.")
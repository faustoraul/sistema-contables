"""Registro central de comandos Flask CLI."""


def register_cli(app):
    from app.cli.migrations import migrate_cmd
    from app.cli.seeders import (
        create_admin_cmd,
        seed_cuentas_cmd,
        seed_empresa_cmd,
        seed_impuestos_cmd,
        seed_roles_cmd,
    )

    app.cli.add_command(migrate_cmd)
    app.cli.add_command(seed_roles_cmd)
    app.cli.add_command(seed_empresa_cmd)
    app.cli.add_command(seed_impuestos_cmd)
    app.cli.add_command(seed_cuentas_cmd)
    app.cli.add_command(create_admin_cmd)
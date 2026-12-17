import click
from flask import current_app
from flask.cli import with_appcontext

from app.services.role_service import get_role_by_code, seed_system_roles
from app.services.user_service import UserServiceError, create_user


@click.command("seed-roles")
@with_appcontext
def seed_roles_cmd():
    """Siembra o actualiza los roles del sistema (idempotente)."""
    db = current_app.extensions["mongo_db"]
    logger = current_app.logger
    result = seed_system_roles(db, logger)
    click.echo(
        f"Roles creados: {result['created']}, actualizados: {result['updated']}"
    )


@click.command("create-admin")
@click.option("--username", envvar="ADMIN_USERNAME", prompt=True)
@click.option("--email", envvar="ADMIN_EMAIL", prompt=True)
@click.option("--full-name", envvar="ADMIN_FULL_NAME", prompt="Nombre completo")
@click.password_option(
    "--password", envvar="ADMIN_PASSWORD", confirmation_prompt=True
)
@with_appcontext
def create_admin_cmd(username, email, full_name, password):
    """Crea un usuario administrador de forma segura."""
    db = current_app.extensions["mongo_db"]
    admin_role = get_role_by_code(db, "admin")
    if admin_role is None:
        raise click.ClickException(
            "Rol 'admin' no existe. Ejecuta primero: flask seed-roles"
        )

    try:
        uid = create_user(
            db,
            username=username,
            email=email,
            password=password,
            full_name=full_name,
            role_id=admin_role["_id"],
        )
    except UserServiceError as exc:
        raise click.ClickException(str(exc))

    click.echo(f"Administrador creado: {username} (id={uid})")


@click.command("seed-empresa")
@with_appcontext
def seed_empresa_cmd():
    """Crea la empresa inicial si no existe (idempotente)."""
    from app.services.empresa_service import get_empresa, save_empresa

    db = current_app.extensions["mongo_db"]
    if get_empresa(db):
        click.echo("Empresa ya configurada.")
        return

    save_empresa(
        db,
        nombre="Empresa Demo SRL",
        rnc="131880681",
        direccion="Av. 27 de Febrero #100, Santo Domingo",
        telefono="809-000-0000",
        email="info@empresa-demo.do",
        itbis_default_code="ITBIS18",
    )
    click.echo("Empresa inicial creada.")


@click.command("seed-impuestos")
@with_appcontext
def seed_impuestos_cmd():
    """Siembra ITBIS estándar de RD (idempotente)."""
    from decimal import Decimal

    from app.services.impuestos_service import (
        create_impuesto,
        get_impuesto_by_codigo,
    )

    db = current_app.extensions["mongo_db"]
    seeds = [
        {"codigo": "ITBIS18", "nombre": "ITBIS 18%", "tasa": Decimal("0.18")},
        {"codigo": "ITBIS16", "nombre": "ITBIS 16%", "tasa": Decimal("0.16")},
        {"codigo": "EXENTO", "nombre": "Exento", "tasa": Decimal("0.00")},
    ]

    creados = 0
    for s in seeds:
        if get_impuesto_by_codigo(db, s["codigo"]) is None:
            create_impuesto(
                db,
                codigo=s["codigo"],
                nombre=s["nombre"],
                tasa=s["tasa"],
            )
            creados += 1

    click.echo(f"Impuestos creados: {creados}")

CUENTAS_SEED = [
    # nivel 1
    {"codigo": "1", "nombre": "Activo", "tipo": "activo"},
    {"codigo": "2", "nombre": "Pasivo", "tipo": "pasivo"},
    {"codigo": "3", "nombre": "Patrimonio", "tipo": "patrimonio"},
    {"codigo": "4", "nombre": "Ingresos", "tipo": "ingreso"},
    {"codigo": "5", "nombre": "Costos", "tipo": "costo"},
    {"codigo": "6", "nombre": "Gastos", "tipo": "gasto"},
    # nivel 2
    {"codigo": "11", "nombre": "Activo Corriente", "tipo": "activo", "padre_codigo": "1"},
    {"codigo": "12", "nombre": "Activo No Corriente", "tipo": "activo", "padre_codigo": "1"},
    {"codigo": "21", "nombre": "Pasivo Corriente", "tipo": "pasivo", "padre_codigo": "2"},
    {"codigo": "31", "nombre": "Capital", "tipo": "patrimonio", "padre_codigo": "3"},
    {"codigo": "32", "nombre": "Resultados", "tipo": "patrimonio", "padre_codigo": "3"},
    {"codigo": "41", "nombre": "Ingresos Operacionales", "tipo": "ingreso", "padre_codigo": "4"},
    {"codigo": "51", "nombre": "Costo de Ventas", "tipo": "costo", "padre_codigo": "5"},
    {"codigo": "61", "nombre": "Gastos Operacionales", "tipo": "gasto", "padre_codigo": "6"},
    # nivel 3
    {"codigo": "1101", "nombre": "Caja", "tipo": "activo", "padre_codigo": "11"},
    {"codigo": "1102", "nombre": "Banco", "tipo": "activo", "padre_codigo": "11"},
    {"codigo": "1103", "nombre": "Cuentas por Cobrar", "tipo": "activo", "padre_codigo": "11"},
    {"codigo": "1104", "nombre": "Inventario", "tipo": "activo", "padre_codigo": "11"},
    {"codigo": "1105", "nombre": "ITBIS Adelantado", "tipo": "activo", "padre_codigo": "11"},
    {"codigo": "1201", "nombre": "Mobiliario y Equipos", "tipo": "activo", "padre_codigo": "12"},
    {"codigo": "2101", "nombre": "Cuentas por Pagar", "tipo": "pasivo", "padre_codigo": "21"},
    {"codigo": "2102", "nombre": "ITBIS por Pagar", "tipo": "pasivo", "padre_codigo": "21"},
    {"codigo": "2103", "nombre": "Retenciones por Pagar", "tipo": "pasivo", "padre_codigo": "21"},
    {"codigo": "3101", "nombre": "Capital Social", "tipo": "patrimonio", "padre_codigo": "31"},
    {"codigo": "3201", "nombre": "Resultados del Ejercicio", "tipo": "patrimonio", "padre_codigo": "32"},
    {"codigo": "4101", "nombre": "Ventas", "tipo": "ingreso", "padre_codigo": "41"},
    {"codigo": "4102", "nombre": "Devoluciones en Ventas", "tipo": "ingreso",
     "padre_codigo": "41", "naturaleza": "deudora"},
    {"codigo": "5101", "nombre": "Costo de Ventas", "tipo": "costo", "padre_codigo": "51"},
    {"codigo": "6101", "nombre": "Gastos Administrativos", "tipo": "gasto", "padre_codigo": "61"},
    {"codigo": "6102", "nombre": "Gastos de Ventas", "tipo": "gasto", "padre_codigo": "61"},
    {"codigo": "6103", "nombre": "Gastos Financieros", "tipo": "gasto", "padre_codigo": "61"},
    {"codigo": "610101", "nombre": "Alquileres", "tipo": "gasto", "padre_codigo": "6101"},
    {"codigo": "610102", "nombre": "Servicios Básicos (Luz, Agua)", "tipo": "gasto", "padre_codigo": "6101"},
    {"codigo": "610103", "nombre": "Telecomunicaciones (Internet)", "tipo": "gasto", "padre_codigo": "6101"},
    {"codigo": "610104", "nombre": "Suministros de Oficina", "tipo": "gasto", "padre_codigo": "6101"},
    {"codigo": "610105", "nombre": "Sueldos y Salarios", "tipo": "gasto", "padre_codigo": "6101"},
]


@click.command("seed-cuentas")
@with_appcontext
def seed_cuentas_cmd():
    """Siembra el plan de cuentas base RD (idempotente)."""
    from app.services.cuentas_service import (
        create_cuenta,
        CuentaServiceError,
        get_by_codigo,
    )

    db = current_app.extensions["mongo_db"]
    creados = 0
    for c in CUENTAS_SEED:
        if get_by_codigo(db, c["codigo"]) is None:
            try:
                create_cuenta(
                    db,
                    codigo=c["codigo"],
                    nombre=c["nombre"],
                    tipo=c["tipo"],
                    naturaleza=c.get("naturaleza"),
                    padre_codigo=c.get("padre_codigo"),
                )
                creados += 1
            except CuentaServiceError as exc:
                click.echo(f"Error al crear {c['codigo']}: {exc}")
                return

    click.echo(f"Cuentas creadas: {creados}")


"""Catálogo canónico de módulos y acciones del sistema."""

MODULES = (
    "empresa",
    "usuarios",
    "roles",
    "contabilidad",
    "clientes",
    "proveedores",
    "inventario",
    "facturacion",
    "compras",
    "cuentas_por_cobrar",
    "cuentas_por_pagar",
    "pagos",
    "caja",
    "bancos",
    "informes",
    "dashboard",
    "auditoria",
    "pos",
)

ACTIONS = ("view", "create", "edit", "delete", "void", "print", "export")
POS_SPECIFIC = ("apertura", "cierre", "descuentos", "devoluciones")

ALL_PERMISSIONS = tuple(f"{m}:{a}" for m in MODULES for a in ACTIONS) + tuple(
    f"pos:{a}" for a in POS_SPECIFIC
)


def expand(module_actions: dict[str, list[str]]) -> list[str]:
    """Convierte {módulo: [acciones]} en una lista plana de permisos ordenada."""
    result = set()
    for module, actions in module_actions.items():
        for action in actions:
            result.add(f"{module}:{action}")
    return sorted(result)
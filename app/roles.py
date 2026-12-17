"""Roles del sistema con su asignación de permisos."""

from app.permissions import ALL_PERMISSIONS, expand

SYSTEM_ROLES = [
    {
        "code": "admin",
        "name": "Administrador",
        "description": "Acceso total al sistema",
        "permissions": list(ALL_PERMISSIONS),
    },
    {
        "code": "contador",
        "name": "Contador",
        "description": "Contabilidad, informes y documentos financieros",
        "permissions": expand(
            {
                "contabilidad": ["view", "create", "edit", "void", "print", "export"],
                "informes": ["view", "print", "export"],
                "clientes": ["view", "create", "edit", "print", "export"],
                "proveedores": ["view", "create", "edit", "print", "export"],
                "cuentas_por_cobrar": ["view", "create", "edit", "print", "export"],
                "cuentas_por_pagar": ["view", "create", "edit", "print", "export"],
                "compras": ["view", "create", "edit", "void", "print", "export"],
                "facturacion": ["view", "create", "edit", "void", "print", "export"],
                "dashboard": ["view"],
                "auditoria": ["view"],
            }
        ),
    },
    {
        "code": "vendedor",
        "name": "Vendedor",
        "description": "Ventas y facturación en POS",
        "permissions": expand(
            {
                "clientes": ["view", "create", "print"],
                "facturacion": ["view", "create", "print"],
                "inventario": ["view"],
                "dashboard": ["view"],
                "pos": ["view", "create", "descuentos"],
            }
        ),
    },
    {
        "code": "pagos",
        "name": "Encargado de Pagos",
        "description": "Pagos, cobros y tesorería",
        "permissions": expand(
            {
                "pagos": ["view", "create", "edit", "void", "print", "export"],
                "cuentas_por_cobrar": ["view", "create", "edit", "print", "export"],
                "cuentas_por_pagar": ["view", "create", "edit", "print", "export"],
                "caja": ["view", "create", "edit", "void", "print"],
                "bancos": ["view", "create", "edit", "void", "print"],
                "informes": ["view", "print", "export"],
                "dashboard": ["view"],
                "proveedores": ["view", "edit"],
            }
        ),
    },
    {
        "code": "cajero",
        "name": "Cajero",
        "description": "POS, caja y facturación",
        "permissions": expand(
            {
                "pos": ["view", "create", "apertura", "cierre", "descuentos"],
                "facturacion": ["view", "create", "print"],
                "clientes": ["view", "create"],
                "caja": ["view", "create", "edit"],
                "inventario": ["view"],
            }
        ),
    },
]
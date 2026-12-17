from functools import wraps

from flask import abort, current_app
from flask_login import current_user, login_required


def permission_required(perm: str):
    """Requiere autenticación y el permiso `modulo:accion` en el rol."""

    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if not current_user.has_permission(perm):
                current_app.logger.info(
                    "Permiso denegado a %s para %s", current_user.username, perm
                )
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator
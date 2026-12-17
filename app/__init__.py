import logging
import os
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, flash, redirect, render_template, request, session, url_for

from app.config import config
from app.extensions import csrf, init_mongo, login_manager


def create_app(config_name=None):
    app = Flask(__name__, instance_relative_config=True)

    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app.config.from_object(config[config_name])
    app.config.from_pyfile("config.py", silent=True)

    os.makedirs(app.instance_path, exist_ok=True)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY es obligatoria")

    init_mongo(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Eximir el POS del CSRF (ya que usa fetch para enviar JSON)
    from app.routes.pos import cobrar
    csrf.exempt(cobrar)

    _register_login(app)
    _configure_logging(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_security_headers(app)
    _register_session_guard(app)

    # Inyectar 'now' en todas las plantillas
    @app.context_processor
    def inject_now():
        from app.utils.datetime_utils import utc_now
        return {'now': utc_now()}

    # Registrar filtro de formato de moneda (ej. 5,000.00)
    @app.template_filter('money')
    def money_filter(value):
        from decimal import Decimal
        if value is None:
            return "0.00"
        try:
            if hasattr(value, 'to_decimal'):
                d = value.to_decimal()
            elif isinstance(value, Decimal):
                d = value
            else:
                d = Decimal(str(value))
            return f"{d:,.2f}"
        except Exception:
            return str(value)

    from app.cli import register_cli
    register_cli(app)

    return app


def _register_login(app):
    from app.models.user import load_user_by_id

    @login_manager.user_loader
    def _load(user_id):
        return load_user_by_id(app.extensions["mongo_db"], user_id)


def _register_blueprints(app):
    from app.routes.asientos import asientos_bp
    from app.routes.auth import auth_bp
    from app.routes.balance import balance_bp
    from app.routes.caja import caja_bp
    from app.routes.categorias import categorias_bp
    from app.routes.clientes import clientes_bp
    from app.routes.cobros import cobros_bp
    from app.routes.compras import compras_bp
    from app.routes.cuentas import cuentas_bp
    from app.routes.diario import diario_bp
    from app.routes.empresa import empresa_bp
    from app.routes.facturas import facturas_bp
    from app.routes.gastos import gastos_bp
    from app.routes.inventario import inventario_bp
    from app.routes.main import main_bp
    from app.routes.mayor import mayor_bp
    from app.routes.pagos import pagos_bp
    from app.routes.pos import pos_bp
    from app.routes.productos import productos_bp
    from app.routes.proveedores import proveedores_bp
    from app.routes.reportes import reportes_bp
    from app.routes.auditoria import auditoria_bp
    from app.routes.periodos import periodos_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(empresa_bp)
    app.register_blueprint(cuentas_bp)
    app.register_blueprint(asientos_bp)
    app.register_blueprint(diario_bp)
    app.register_blueprint(mayor_bp)
    app.register_blueprint(balance_bp)
    app.register_blueprint(clientes_bp)
    app.register_blueprint(proveedores_bp)
    app.register_blueprint(categorias_bp)
    app.register_blueprint(productos_bp)
    app.register_blueprint(inventario_bp)
    app.register_blueprint(facturas_bp)
    app.register_blueprint(compras_bp)
    app.register_blueprint(cobros_bp)
    app.register_blueprint(pagos_bp)
    app.register_blueprint(gastos_bp)
    app.register_blueprint(caja_bp)
    app.register_blueprint(pos_bp)
    app.register_blueprint(reportes_bp)
    app.register_blueprint(auditoria_bp)
    app.register_blueprint(periodos_bp)



def _register_error_handlers(app):
    @app.errorhandler(403)
    def _forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def _not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def _server_error(e):
        app.logger.exception("Error 500")
        return render_template("errors/500.html"), 500


def _register_security_headers(app):
    @app.after_request
    def _headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        # CSP actualizada para permitir Chart.js (script inline y CDN)
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data:; "
            "font-src 'self' data: https://cdn.jsdelivr.net; "
            "connect-src 'self'; "
            "frame-ancestors 'none'; "
            "form-action 'self'; "
            "base-uri 'self'; "
            "object-src 'none'",
        )
        return response


def _register_session_guard(app):
    from flask_login import current_user, logout_user

    @app.before_request
    def _session_version_guard():
        if not current_user.is_authenticated:
            if session.get("_user_id") is not None and session.get("sv") is None:
                session.clear()
            return None

        if session.get("sv") != current_user.session_version:
            logout_user()
            session.clear()
            flash("Tu sesión expiró. Inicia sesión de nuevo.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return None


def _configure_logging(app):
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s in %(module)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    file_handler = None
    if not os.environ.get("RENDER"):
        log_path = os.path.join(app.instance_path, "app.log")
        file_handler = RotatingFileHandler(
            log_path, maxBytes=1_000_000, backupCount=5, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)

    app.logger.handlers.clear()
    app.logger.addHandler(stream_handler)
    if file_handler:
        app.logger.addHandler(file_handler)

    app.logger.setLevel(logging.INFO)
    app.logger.info(
        "Aplicación iniciada en modo debug=%s, db=%s",
        app.debug,
        app.config.get("MONGODB_DB"),
    )
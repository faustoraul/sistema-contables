from flask import (
    Blueprint, current_app, flash, redirect,
    render_template, request, session, url_for
)
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import get_db
from app.forms.auth import ForgotPasswordForm, LoginForm, ResetPasswordForm
from app.models.user import User
from app.services import rate_limit_service, auditoria_service
from app.services.auth_service import authenticate
from app.services.password_reset_service import (
    ResetTokenError, consume_reset_token,
    find_valid_reset_token, generate_reset_token,
)
from app.services.user_service import get_user_by_email
from app.utils.validators import normalize_email

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _client_ip() -> str:
    return request.remote_addr or "unknown"


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        db = get_db()
        ident = f"login:{_client_ip()}"
        if not rate_limit_service.allow(
            db, ident,
            current_app.config["LOGIN_RATE_LIMIT"],
            current_app.config["LOGIN_RATE_WINDOW_SECONDS"],
        ):
            flash("Demasiados intentos. Intenta más tarde.", "danger")
            return render_template("auth/login.html", form=form), 429

        user_doc, reason = authenticate(db, form.username.data, form.password.data)
        rate_limit_service.record(db, ident, success=(reason == "ok"))

        if reason == "ok":
            user = User(user_doc, db.roles.find_one({"_id": user_doc["role_id"]}))
            login_user(user, remember=form.remember.data)
            session["sv"] = user_doc["session_version"]
            session.permanent = True
            
            # Auditar login exitoso
            auditoria_service.registrar(
                db,
                usuario_id=user_doc["_id"],
                usuario_username=user_doc["username"],
                accion="login",
                modulo="auth",
                descripcion="Inicio de sesión exitoso",
                ip=_client_ip(),
                user_agent=request.user_agent.string or "",
            )

            target = request.args.get("next")
            if target and target.startswith("/") and not target.startswith("//"):
                return redirect(target)
            return redirect(url_for("main.dashboard"))

        if reason == "locked":
            flash("Cuenta bloqueada temporalmente. Intenta más tarde.", "danger")
        elif reason == "inactive":
            flash("Usuario inactivo. Contacta al administrador.", "danger")
        else:
            flash("Credenciales inválidas.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    db = get_db()
    # Auditar logout antes de cerrar sesión
    auditoria_service.registrar(
        db,
        usuario_id=current_user.id,
        usuario_username=current_user.username,
        accion="logout",
        modulo="auth",
        descripcion="Cierre de sesión",
        ip=_client_ip(),
        user_agent=request.user_agent.string or "",
    )
    logout_user()
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        db = get_db()
        email = normalize_email(form.email.data)
        user = get_user_by_email(db, email)
        if user and user.get("active"):
            token = generate_reset_token(
                db, user["_id"],
                current_app.config["RESET_TOKEN_TTL_SECONDS"],
            )
            url = url_for("auth.reset_password", token=token, _external=True)
            current_app.logger.info("Enlace de recuperación para %s: %s", email, url)
        flash(
            "Si el correo está registrado, recibirás un enlace de recuperación.",
            "info",
        )
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot_password.html", form=form)


@auth_bp.route("/reset/<token>", methods=["GET", "POST"])
def reset_password(token):
    db = get_db()
    if find_valid_reset_token(db, token) is None:
        flash("Enlace de recuperación inválido o vencido.", "danger")
        return redirect(url_for("auth.login"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        try:
            consume_reset_token(
                db, current_app.extensions["mongo_client"], token, form.password.data
            )
        except ResetTokenError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("auth.login"))
        flash("Contraseña actualizada. Inicia sesión.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html", form=form, token=token)
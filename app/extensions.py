from flask_login import LoginManager
from flask_wtf import CSRFProtect
from pymongo import MongoClient

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Inicia sesión para continuar."
login_manager.login_message_category = "warning"
login_manager.session_protection = "strong"

csrf = CSRFProtect()


def init_mongo(app):
    client = MongoClient(
        app.config["MONGODB_URI"],
        serverSelectionTimeoutMS=5000,
        tz_aware=True,
    )
    app.extensions["mongo_client"] = client
    app.extensions["mongo_db"] = client[app.config["MONGODB_DB"]]
    return client


def get_db():
    from flask import current_app
    return current_app.extensions["mongo_db"]


def get_client():
    from flask import current_app
    return current_app.extensions["mongo_client"]
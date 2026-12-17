import logging
import os

import pytest
from pymongo import MongoClient


@pytest.fixture(scope="session")
def app():
    os.environ["FLASK_ENV"] = "testing"
    from app import create_app

    app = create_app("testing")
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    yield app
    try:
        app.extensions["mongo_client"].close()
    except Exception:
        pass


@pytest.fixture()
def db(app):
    client = MongoClient(
        app.config["MONGODB_URI"],
        serverSelectionTimeoutMS=5000,
        tz_aware=True,
    )
    database = client[app.config["MONGODB_DB"]]
    for name in database.list_collection_names():
        database[name].drop()

    from migrations.runner import apply_all
    apply_all(database, logging.getLogger("pytest.migrations"))

    yield database

    for name in database.list_collection_names():
        database[name].drop()
    client.close()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def seeded_admin(db):
    from app.services.role_service import get_role_by_code, seed_system_roles
    from app.services.user_service import create_user

    seed_system_roles(db)
    role = get_role_by_code(db, "admin")
    create_user(
        db,
        username="admin",
        email="admin@example.com",
        password="longenoughpass",
        full_name="Admin",
        role_id=role["_id"],
    )
    return {"username": "admin", "password": "longenoughpass", "id": role["_id"]}


def _login(client, username, password):
    return client.post(
        "/auth/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )


@pytest.fixture()
def logged_client(client, seeded_admin):
    r = _login(client, seeded_admin["username"], seeded_admin["password"])
    assert r.status_code in (302, 303)
    return client
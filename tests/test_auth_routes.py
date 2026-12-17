from bson import ObjectId


def test_root_redirects_to_login(client):
    r = client.get("/")
    assert r.status_code == 302
    assert "/auth/login" in r.headers["Location"]


def test_login_page_loads(client):
    r = client.get("/auth/login")
    assert r.status_code == 200
    assert b"Iniciar sesi" in r.data


def test_login_valid_credentials(client, seeded_admin):
    r = client.post(
        "/auth/login",
        data={"username": "admin", "password": "longenoughpass"},
    )
    assert r.status_code == 302
    assert "/dashboard" in r.headers["Location"]


def test_login_invalid_credentials(client, seeded_admin):
    r = client.post(
        "/auth/login",
        data={"username": "admin", "password": "wrongpass"},
    )
    assert r.status_code == 200
    assert b"Credenciales inv" in r.data


def test_login_inactive_user(client, db, seeded_admin):
    from app.services.user_service import deactivate_user

    user = db.users.find_one({"username": "admin"})
    deactivate_user(db, user["_id"])
    r = client.post(
        "/auth/login",
        data={"username": "admin", "password": "longenoughpass"},
    )
    assert r.status_code == 200


def test_login_locked_user(client, db, seeded_admin):
    from app.services.auth_service import authenticate

    for _ in range(5):
        authenticate(db, "admin", "wrongpass")
    r = client.post(
        "/auth/login",
        data={"username": "admin", "password": "longenoughpass"},
    )
    assert r.status_code == 200
    assert b"bloqueada" in r.data or b"Credenciales" in r.data


def test_dashboard_requires_login(client):
    r = client.get("/dashboard")
    assert r.status_code == 302
    assert "/auth/login" in r.headers["Location"]


def test_dashboard_after_login(logged_client):
    r = logged_client.get("/dashboard")
    assert r.status_code == 200
    # El dashboard actual (Fase 24) es el Panel de Control con KPIs y gráfico.
    # Verificamos un texto que sí está presente en esa plantilla.
    assert b"Panel de Control" in r.data


def test_logout_clears_session(logged_client):
    r = logged_client.post("/auth/logout")
    assert r.status_code == 302
    r = logged_client.get("/dashboard")
    assert r.status_code == 302


def test_logout_requires_post(client, seeded_admin):
    client.post(
        "/auth/login",
        data={"username": "admin", "password": "longenoughpass"},
    )
    r = client.get("/auth/logout")
    assert r.status_code == 405


def test_session_invalidated_on_session_version_bump(logged_client, db):
    r = logged_client.get("/dashboard")
    assert r.status_code == 200

    # Bump session_version as if password changed elsewhere
    user = db.users.find_one({"username": "admin"})
    db.users.update_one(
        {"_id": user["_id"]}, {"$inc": {"session_version": 1}}
    )

    r = logged_client.get("/dashboard")
    assert r.status_code == 302
    assert "/auth/login" in r.headers["Location"]
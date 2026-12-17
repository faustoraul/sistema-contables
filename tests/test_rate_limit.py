def test_login_rate_limit(client, seeded_admin, app):
    app.config["LOGIN_RATE_LIMIT"] = 3
    for _ in range(3):
        client.post(
            "/auth/login",
            data={"username": "admin", "password": "wrongpass"},
        )
    r = client.post(
        "/auth/login",
        data={"username": "admin", "password": "wrongpass"},
    )
    assert r.status_code == 429
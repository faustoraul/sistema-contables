def test_security_headers_present(client):
    r = client.get("/auth/login")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in r.headers
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"


def test_404_page(client):
    r = client.get("/ruta-inexistente")
    assert r.status_code == 404
    assert b"404" in r.data
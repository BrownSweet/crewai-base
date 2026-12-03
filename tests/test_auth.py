from crewai_base.core.security import COOKIE


def test_setup_auth_logout_and_protected_routes(client):
    assert client.get("/api/v1/auth/status").json()["configured"] is False
    assert client.get("/api/v1/files").status_code == 401
    body = {"username": "admin", "password": "test-password-123", "bootstrap_token": "wrong"}
    assert client.post("/api/v1/auth/setup", json=body).status_code == 403
    body["bootstrap_token"] = "test-bootstrap-credential-not-real"
    response = client.post("/api/v1/auth/setup", json=body)
    assert response.status_code == 200
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=strict" in response.headers["set-cookie"]
    assert client.get("/api/v1/auth/status").json()["authenticated"] is True
    assert client.post("/api/v1/auth/setup", json=body).status_code == 409
    assert client.get("/api/v1/files").status_code == 200
    old_token = client.cookies.get(COOKIE)
    client.post("/api/v1/auth/logout", json={})
    assert client.get("/api/v1/runs").status_code == 401
    client.cookies.set(COOKIE, old_token)
    assert client.get("/api/v1/runs").status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "wrong-password-123"}
        ).status_code
        == 401
    )


def test_password_change_revokes_every_session(admin):
    token = admin.cookies.get(COOKIE)
    assert (
        admin.put(
            "/api/v1/auth/password",
            json={"current_password": "test-password-123", "new_password": "new-password-456"},
        ).status_code
        == 200
    )
    admin.cookies.set(COOKIE, token)
    assert admin.get("/api/v1/files").status_code == 401
    admin.cookies.clear()
    assert (
        admin.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "test-password-123"}
        ).status_code
        == 401
    )
    assert (
        admin.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "new-password-456"}
        ).status_code
        == 200
    )


def test_request_header_host_and_secret_safe_validation(client):
    response = client.post(
        "/api/v1/auth/setup", json={"password": "sensitive-input"}, headers={"X-Requested-With": ""}
    )
    assert response.status_code == 403
    response = client.post("/api/v1/auth/setup", json={"password": "sensitive-input"})
    assert response.status_code == 422
    assert "sensitive-input" not in response.text
    assert client.get("/api/v1/auth/status", headers={"host": "evil.example"}).status_code == 400


def test_auth_rate_limit(client):
    for _ in range(10):
        assert (
            client.post(
                "/api/v1/auth/login", json={"username": "nobody", "password": "test-password-123"}
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/api/v1/auth/login", json={"username": "nobody", "password": "test-password-123"}
        ).status_code
        == 429
    )

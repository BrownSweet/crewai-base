from io import BytesIO

from PIL import Image
from typer.testing import CliRunner

from crewai_base.cli import app as cli
from crewai_base.core.security import COOKIE


def test_system_branding_icon_and_authenticated_openapi(admin):
    assert admin.get("/api/v1/system/config").json()["project_name"] == "CrewAI Base"
    assert admin.put("/api/v1/system/config", json={"project_name": "My AI App"}).status_code == 200
    assert admin.get("/api/v1/system/config").json()["project_name"] == "My AI App"
    output = BytesIO()
    Image.new("RGB", (400, 400), "#226633").save(output, format="PNG")
    assert (
        admin.put("/api/v1/system/icon", files={"file": ("icon.png", output.getvalue())}).status_code == 200
    )
    assert admin.get("/api/v1/system/config").json()["has_icon"] is True
    image = admin.get("/api/v1/system/icon")
    assert image.headers["content-type"] == "image/png"
    assert Image.open(BytesIO(image.content)).size == (256, 256)
    assert "/api/v1/runs" in admin.get("/api/v1/openapi.json").json()["paths"]
    admin.cookies.clear()
    assert admin.get("/api/v1/openapi.json").status_code == 401
    assert admin.get("/api/v1/system/icon").status_code == 200


def test_cli_password_reset_revokes_sessions_without_echo(admin, app, settings, monkeypatch):
    token = admin.cookies.get(COOKIE)
    passwords = iter(["new-cli-password-123", "new-cli-password-123"])
    monkeypatch.setattr("crewai_base.cli.getpass", lambda prompt: next(passwords))
    monkeypatch.setattr("crewai_base.cli.get_settings", lambda: settings)
    monkeypatch.setattr("crewai_base.db.session.make_engine", lambda settings: app.state.engine)
    # Avoid disposing the in-memory SQLite fixture until its owner closes it.
    monkeypatch.setattr(app.state.engine, "dispose", lambda: None)
    result = CliRunner().invoke(cli, ["reset-password"])
    assert result.exit_code == 0, result.output
    assert "new-cli-password-123" not in result.output
    admin.cookies.set(COOKIE, token)
    assert admin.get("/api/v1/files").status_code == 401
    assert (
        admin.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "new-cli-password-123"}
        ).status_code
        == 200
    )

import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
render = runpy.run_path(str(ROOT / "docker/render_nginx.py"))["render"]
template = (ROOT / "docker/nginx.conf.template").read_text()


@pytest.mark.parametrize("base", ["/", "/crewai/", "/tools/base"])
def test_prefix_contract_static_api_cookie_and_sse(base):
    config = render(template, base)
    normalized = base if base.endswith("/") else base + "/"
    assert f"location {normalized}api/" in config
    assert f"proxy_cookie_path ~^/$ {normalized};" in config
    assert f"try_files $uri {normalized}index.html" in config
    assert "proxy_buffering off" in config
    assert "127.0.0.1:8000/api/" in config
    assert "__BASE__" not in config


@pytest.mark.parametrize("base", ["//bad/", "/a;b/", "relative", "/healthz/", "/../"])
def test_bad_prefix_is_rejected(base):
    with pytest.raises(ValueError):
        render(template, base)


def test_secure_cookie_flag(client, settings):
    settings.cookie_secure = True
    response = client.post(
        "/api/v1/auth/setup",
        json={
            "username": "admin",
            "password": "test-password-123",
            "bootstrap_token": "test-bootstrap-credential-not-real",
        },
    )
    assert "Secure" in response.headers["set-cookie"]
    # HTTP clients do not send a Secure cookie.
    assert client.get("/api/v1/files").status_code == 401

import os
import socket
from pathlib import Path

os.environ["CREWAI_STORAGE_DIR"] = str(Path(__file__).parent / ".crewai-test-storage")

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from crewai_base.api.app import create_app
from crewai_base.core.config import Settings
from crewai_base.db import models  # noqa: F401
from crewai_base.db.base import Base


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch):
    original = socket.socket.connect

    def connect(sock, address):
        if isinstance(address, tuple) and address[0] not in {"127.0.0.1", "::1", "localhost"}:
            raise RuntimeError("离线测试禁止外部网络")
        return original(sock, address)

    monkeypatch.setattr(socket.socket, "connect", connect)


@pytest.fixture()
def settings(tmp_path):
    return Settings(
        _env_file=None,
        app_secret_key=Fernet.generate_key().decode(),
        bootstrap_token="test-bootstrap-credential-not-real",
        upload_dir=tmp_path / "uploads",
        data_dir=tmp_path / "data",
        max_input_chars=10000,
    )


@pytest.fixture()
def app(settings):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    app = create_app(settings, engine)
    yield app
    engine.dispose()


@pytest.fixture()
def client(app):
    with TestClient(app, base_url="http://localhost") as client:
        client.headers["X-Requested-With"] = "crewai-base"
        yield client


@pytest.fixture()
def admin(client):
    response = client.post(
        "/api/v1/auth/setup",
        json={
            "username": "admin",
            "password": "test-password-123",
            "bootstrap_token": "test-bootstrap-credential-not-real",
        },
    )
    assert response.status_code == 200
    return client


@pytest.fixture()
def configured(admin):
    response = admin.post(
        "/api/v1/models",
        json={
            "name": "离线模型",
            "base_url": "http://127.0.0.1:39090/v1",
            "model": "test-model",
            "api_key": "synthetic-test-key",
            "timeout_seconds": 5,
        },
    )
    assert response.status_code == 201, response.text
    profile = response.json()
    assert (
        admin.put("/api/v1/models/bindings/document_summary", json={"profile_id": profile["id"]}).status_code
        == 200
    )
    return admin, profile

from types import SimpleNamespace

from openai import APITimeoutError
import httpx
from sqlalchemy import select

from crewai_base.ai.worker import claim_next, execute_one
from crewai_base.modules.usage.models import Usage
from test_runs import RESULT


def install_provider(monkeypatch, response=None, error=None):
    class Provider:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=self)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def create(self, **kwargs):
            if error:
                raise error
            return response

    monkeypatch.setattr("crewai_base.ai.provider.OpenAI", Provider)


def response(text, usage=None, finish="stop"):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=finish)], usage=usage
    )


def test_actual_gateway_inside_real_flow_and_usage(configured, app, settings, monkeypatch):
    import json

    client, profile = configured
    profile.update(input_price=1.0, output_price=2.0)
    client.put(f"/api/v1/models/{profile['id']}", json=profile)
    row = client.post("/api/v1/runs", json={"text": "需要整理的原文"}).json()
    install_provider(
        monkeypatch, response(json.dumps(RESULT), SimpleNamespace(prompt_tokens=100, completion_tokens=50))
    )
    claim_next(app.state.sessions)
    execute_one(settings, app.state.sessions, app.state.registry, row["id"])
    detail = client.get(f"/api/v1/runs/{row['id']}").json()
    assert detail["status"] == "succeeded", detail
    report = client.get("/api/v1/usage").json()
    assert report["total_calls"] == 1
    assert report["items"][0]["input_tokens"] == 100
    assert abs(report["known_cost"] - 0.0002) < 1e-10


def test_connection_failure_timeout_unknown_usage_and_no_secret_echo(configured, app, monkeypatch):
    client, profile = configured
    install_provider(monkeypatch, response("OK"))
    assert client.post(f"/api/v1/models/{profile['id']}/test").status_code == 200
    install_provider(monkeypatch, error=RuntimeError("provider exposes synthetic-test-key"))
    failed = client.post(f"/api/v1/models/{profile['id']}/test")
    assert failed.status_code == 502 and "synthetic-test-key" not in failed.text
    install_provider(monkeypatch, error=APITimeoutError(request=httpx.Request("POST", "http://localhost")))
    assert client.post(f"/api/v1/models/{profile['id']}/test").status_code == 504
    report = client.get("/api/v1/usage").json()
    assert report["total_calls"] == 3 and report["known_cost"] is None
    assert report["unknown_cost_calls"] == 3
    with app.state.sessions() as db:
        assert len(list(db.scalars(select(Usage).where(Usage.status == "failed")))) == 2


def test_profile_edit_retains_key_and_invalid_url(configured):
    client, profile = configured
    assert client.put(f"/api/v1/models/{profile['id']}", json=profile).status_code == 200
    assert (
        client.put(
            f"/api/v1/models/{profile['id']}",
            json={**profile, "base_url": "https://user:secret@example.com/v1"},
        ).status_code
        == 422
    )
    assert "api_key" not in client.get("/api/v1/models").text

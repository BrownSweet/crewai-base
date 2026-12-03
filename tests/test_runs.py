from sqlalchemy import select

from crewai_base.ai.worker import claim_next, execute_one, recover
from crewai_base.modules.models.models import Secret
from crewai_base.modules.runs.models import Run
from crewai_base.modules.runs.service import event_rows
from stub_llm import StubLLM, prompt_text

RESULT = {
    "title": "框架摘要",
    "summary": "一个可复用的 Web 框架。",
    "key_points": ["按模块组织", "独立后台任务"],
}


def test_real_crewai_flow_worker_sse_retry_and_frozen_snapshot(configured, app, settings):
    client, profile = configured
    response = client.post(
        "/api/v1/runs", json={"text": "项目事实：一个可复用的 Web 框架", "title": "第一次运行"}
    )
    assert response.status_code == 202
    run = response.json()
    assert "synthetic-test-key" not in response.text
    llm = StubLLM(responses=[RESULT])
    assert claim_next(app.state.sessions) == run["id"]
    assert claim_next(app.state.sessions) is None
    execute_one(settings, app.state.sessions, app.state.registry, run["id"], llm=llm)
    detail = client.get(f"/api/v1/runs/{run['id']}").json()
    assert detail["status"] == "succeeded" and detail["result"] == RESULT
    assert "## 要点" in detail["markdown"]
    assert "项目事实" in prompt_text(llm.calls[0])
    assert len(llm.calls) == 1
    stream = client.get(f"/api/v1/runs/{run['id']}/events")
    assert "event: done" in stream.text and "运行完成" in stream.text
    with app.state.sessions() as db:
        rows = event_rows(db, run["id"])
        secret_id = db.get(Run, run["id"]).secret_id
    replay = client.get(f"/api/v1/runs/{run['id']}/events", headers={"Last-Event-ID": str(rows[-2]["id"])})
    assert "运行完成" in replay.text and "输入已准备" not in replay.text
    assert (
        client.put(
            f"/api/v1/models/{profile['id']}",
            json={**profile, "model": "new-model", "api_key": "new-synthetic-key"},
        ).status_code
        == 200
    )
    retry = client.post(f"/api/v1/runs/{run['id']}/retry", json={}).json()
    assert retry["retry_of"] == run["id"] and retry["model_snapshot"]["model"] == "test-model"
    with app.state.sessions() as db:
        assert db.get(Run, retry["id"]).secret_id == secret_id
        assert "synthetic-test-key" not in db.get(Secret, secret_id).ciphertext


def test_restart_does_not_replay_active_work(configured, app):
    client, _ = configured
    run = client.post("/api/v1/runs", json={"text": "first"}).json()
    pending = client.post("/api/v1/runs", json={"text": "second"}).json()
    assert claim_next(app.state.sessions) == run["id"]
    assert client.post(f"/api/v1/runs/{run['id']}/retry", json={}).status_code == 409
    recover(app.state.sessions)
    assert client.get(f"/api/v1/runs/{run['id']}").json()["status"] == "interrupted"
    assert claim_next(app.state.sessions) == pending["id"]


def test_preflight_limits_and_model_requirements(admin, configured, settings):
    client, _ = configured
    assert client.post("/api/v1/runs", json={}).status_code == 400
    assert client.post("/api/v1/runs", json={"text": "x" * 10001}).status_code == 400
    assert client.post("/api/v1/runs", json={"text": "x", "workflow_id": "missing"}).status_code == 404
    assert client.post("/api/v1/runs", json={"text": "x", "file_ids": ["missing"]}).status_code == 404


def test_failed_output_is_not_success(configured, app, settings):
    client, _ = configured
    run = client.post("/api/v1/runs", json={"text": "资料"}).json()
    claim_next(app.state.sessions)
    llm = StubLLM(responses=[{"title": "invalid", "summary": "invalid", "key_points": [" "]}])
    execute_one(settings, app.state.sessions, app.state.registry, run["id"], llm=llm)
    detail = client.get(f"/api/v1/runs/{run['id']}").json()
    assert detail["status"] == "failed" and detail["result"] is None


def test_document_snapshot_is_immutable(configured, app):
    client, _ = configured
    file = client.post("/api/v1/files", files={"file": ("doc.txt", b"Original source")}).json()
    run = client.post("/api/v1/runs", json={"file_ids": [file["id"]]}).json()
    assert run["input_payload"]["files"][0]["text"] == "Original source"
    assert client.post("/api/v1/runs", json={"file_ids": [file["id"], file["id"]]}).status_code == 400
    with app.state.sessions() as db:
        assert db.scalar(select(Run).where(Run.id == run["id"])).input_payload["source_text"]

import logging
import multiprocessing
import os
import signal
import time
from hashlib import sha256
from contextlib import redirect_stderr, redirect_stdout

from sqlalchemy import select, text, update

from crewai_base.core.config import get_settings
from crewai_base.core.errors import AppError
from crewai_base.db.base import now
from crewai_base.db.session import make_engine, make_sessions
from crewai_base.modules.models.service import read_key
from crewai_base.modules.runs.models import Run
from crewai_base.modules.runs.service import add_event
from crewai_base.modules.system.models import WorkerState
from crewai_base.modules.usage.models import Usage

logger = logging.getLogger(__name__)


def recover(sessions):
    with sessions.begin() as db:
        for row in db.scalars(select(Run).where(Run.status == "running").with_for_update()):
            row.status, row.finished_at, row.error = "interrupted", now(), "Worker 已重启，请手动重试"
            db.execute(
                update(Usage)
                .where(Usage.run_id == row.id, Usage.status == "pending")
                .values(status="interrupted")
            )
            add_event(db, row.id, "interrupted", row.error)


def heartbeat(sessions, run_id=None):
    with sessions.begin() as db:
        db.merge(WorkerState(id=1, heartbeat_at=now(), active_run_id=run_id))


def claim_next(sessions):
    with sessions.begin() as db:
        row = db.scalar(
            select(Run)
            .where(Run.status == "queued")
            .order_by(Run.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not row:
            return None
        row.status, row.started_at = "running", now()
        add_event(db, row.id, "running", "Worker 已开始执行")
        return row.id


def fail(sessions, run_id, message, status="failed"):
    with sessions.begin() as db:
        row = db.get(Run, run_id)
        if row and row.status == "running":
            row.status, row.error, row.finished_at = status, message, now()
            db.execute(
                update(Usage).where(Usage.run_id == row.id, Usage.status == "pending").values(status=status)
            )
            add_event(db, row.id, status, message)


def execute_one(settings, sessions, registry, run_id, llm=None):
    try:
        with sessions() as db:
            row = db.get(Run, run_id)
            workflow = registry.require(row.workflow_id)
            if workflow.version != row.workflow_version:
                raise AppError("version_changed", "工作流版本已变化，请重新创建任务")
            if llm is None:
                from crewai_base.ai.provider import make_llm

                llm = make_llm(
                    row.model_snapshot,
                    read_key(db, settings, row.secret_id),
                    sessions,
                    workflow.purpose,
                    row.id,
                )
            source = row.input_payload["source_text"]

        def progress(kind, message):
            with sessions.begin() as event_db:
                add_event(event_db, run_id, kind, message)

        output = workflow.execute(source, llm, progress)
        if (
            not isinstance(output, dict)
            or not isinstance(output.get("result"), dict)
            or not isinstance(output.get("markdown"), str)
        ):
            raise AppError("invalid_workflow_output", "工作流输出不符合底座契约")
        with sessions.begin() as db:
            row = db.get(Run, run_id)
            if row.status != "running":
                return
            row.result, row.markdown = output["result"], output["markdown"]
            row.status, row.finished_at = "succeeded", now()
            add_event(db, run_id, "succeeded", "运行完成")
    except AppError as exc:
        fail(sessions, run_id, exc.message)
    except Exception:
        fail(sessions, run_id, "工作流执行失败，请检查模型兼容性、输入或重新配置模型")
    logger.info("run_finished id=%s", run_id)


def child_entry(run_id):
    from crewai_base.bootstrap import build_registry

    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    os.environ["CREWAI_STORAGE_DIR"] = str((settings.data_dir / "crewai").resolve())
    engine = make_engine(settings)
    # Framework console output may contain source material. Persist only explicit safe progress events.
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        execute_one(settings, make_sessions(engine), build_registry(), run_id)
    engine.dispose()


def run_forever():
    settings = get_settings()
    lock_name = "crewai-base-worker-" + sha256(settings.mysql_database.encode()).hexdigest()[:32]
    engine = make_engine(settings)
    sessions = make_sessions(engine)
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    child = None
    active_id = None
    with engine.connect() as guard:
        if guard.scalar(text("SELECT GET_LOCK(:name, 0)"), {"name": lock_name}) != 1:
            raise RuntimeError("同一数据库已有 Worker；第一版只允许一个 Worker")
        recover(sessions)
        try:
            while not stopping:
                # A dropped lock connection must stop the child before another Worker can proceed.
                if (
                    guard.scalar(text("SELECT IS_USED_LOCK(:name) = CONNECTION_ID()"), {"name": lock_name})
                    != 1
                ):
                    raise RuntimeError("Worker 数据库锁已丢失")
                active_id = claim_next(sessions)
                heartbeat(sessions, active_id)
                if not active_id:
                    time.sleep(settings.worker_poll_seconds)
                    continue
                with sessions() as db:
                    timeout = db.get(Run, active_id).model_snapshot["timeout_seconds"] + 60
                child = multiprocessing.get_context("spawn").Process(target=child_entry, args=(active_id,))
                child.start()
                deadline = time.monotonic() + timeout
                while child.is_alive() and not stopping and time.monotonic() < deadline:
                    child.join(timeout=1)
                    guard.scalar(text("SELECT 1"))
                    heartbeat(sessions, active_id)
                if child.is_alive():
                    child.terminate()
                    child.join(timeout=5)
                    if child.is_alive():
                        child.kill()
                        child.join()
                    fail(
                        sessions,
                        active_id,
                        "Worker 停止，任务已中断" if stopping else "运行超过总时限，请手动重试",
                        "interrupted" if stopping else "failed",
                    )
                else:
                    fail(sessions, active_id, "执行进程意外退出，请手动重试")
                heartbeat(sessions)
                child, active_id = None, None
        finally:
            if child and child.is_alive():
                child.terminate()
                child.join(timeout=5)
                if child.is_alive():
                    child.kill()
                    child.join()
            guard.execute(text("SELECT RELEASE_LOCK(:name)"), {"name": lock_name})
    engine.dispose()

from getpass import getpass
from pathlib import Path

import typer
from alembic import command
from alembic.config import Config
from sqlalchemy import delete

from crewai_base.core.config import get_settings
from crewai_base.core.logging import configure_logging

app = typer.Typer(help="CrewAI Web 底座管理命令")


@app.command()
def api():
    import uvicorn

    settings = get_settings()
    configure_logging()
    uvicorn.run(
        "crewai_base.api.app:create_app",
        factory=True,
        host=settings.api_host,
        port=settings.api_port,
        access_log=False,
        proxy_headers=True,
        forwarded_allow_ips="127.0.0.1",
    )


@app.command()
def worker():
    from crewai_base.ai.worker import run_forever

    configure_logging()
    run_forever()


@app.command("db-upgrade")
def db_upgrade():
    command.upgrade(Config(str(Path.cwd() / "alembic.ini")), "head")


@app.command("reset-password")
def reset_password():
    from crewai_base.core.security import password_hash
    from crewai_base.db.session import make_engine, make_sessions
    from crewai_base.modules.auth.models import Admin, Session

    first, second = getpass("新密码（至少 10 字符）："), getpass("再次输入：")
    if first != second or not 10 <= len(first) <= 128:
        raise typer.BadParameter("两次密码须一致，长度 10–128 字符")
    engine = make_engine(get_settings())
    with make_sessions(engine).begin() as db:
        admin = db.get(Admin, 1)
        if not admin:
            raise typer.BadParameter("尚未初始化管理员，请先通过网页创建")
        admin.password_hash = password_hash.hash(first)
        db.execute(delete(Session))
    engine.dispose()
    print("密码已重置，所有会话已失效")


@app.command()
def healthcheck():
    import httpx
    from crewai_base.db.base import now
    from crewai_base.db.session import make_engine, make_sessions
    from crewai_base.modules.system.models import WorkerState

    try:
        httpx.get("http://127.0.0.1:8080/healthz", timeout=3, trust_env=False).raise_for_status()
        engine = make_engine(get_settings())
        with make_sessions(engine)() as db:
            row = db.get(WorkerState, 1)
            if not row or now() - row.heartbeat_at > 15:
                raise ValueError("Worker offline")
        engine.dispose()
    except Exception:
        raise typer.Exit(1) from None


if __name__ == "__main__":
    app()

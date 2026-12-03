"""CLI entrypoint adapted from the official 1.15.30 Flow scaffold."""

import sys
import time
from pathlib import Path

from crewai_base.bootstrap import build_registry
from crewai_base.core.config import get_settings
from crewai_base.db.session import make_engine, make_sessions
from crewai_base.modules.runs.models import Run
from crewai_base.modules.runs.service import TERMINAL, RunInput, create_run


def kickoff():
    settings = get_settings()
    engine = make_engine(settings)
    sessions = make_sessions(engine)
    source = (
        sys.argv[1] if len(sys.argv) > 1 else "这是一个以 FastAPI、Vue 和 CrewAI 构建的可复用 Web 应用底座。"
    )
    with sessions() as db:
        data = create_run(db, settings, build_registry(), RunInput(text=source, title="CLI 文档整理"))
    print(f"已创建运行：{data['id']}，等待独立 Worker 完成")
    deadline = time.monotonic() + data["model_snapshot"]["timeout_seconds"] + 120
    try:
        while time.monotonic() < deadline:
            with sessions() as db:
                row = db.get(Run, data["id"])
                if row.status in TERMINAL:
                    if row.status != "succeeded":
                        raise RuntimeError(row.error or "运行失败")
                    print(row.markdown)
                    return
            time.sleep(1)
        raise RuntimeError("等待超时，请在网页查看任务状态；任务未被取消")
    finally:
        engine.dispose()


def plot():
    from crewai_base.examples.document_summary.flow import DocumentSummaryFlow
    import shutil

    output = Path("data/flow-preview")
    output.mkdir(parents=True, exist_ok=True)
    path = Path(DocumentSummaryFlow(llm=None).plot("document_summary.html", show=False))
    shutil.copytree(path.parent, output, dirs_exist_ok=True)
    print(output.resolve() / path.name)


if __name__ == "__main__":
    kickoff()

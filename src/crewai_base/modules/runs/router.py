import asyncio
import json

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from crewai_base.api.deps import get_db, require_admin
from crewai_base.core.errors import AppError
from crewai_base.core.security import COOKIE, token_hash
from crewai_base.db.base import now
from crewai_base.modules.auth.models import Session
from crewai_base.modules.runs.models import Run
from crewai_base.modules.runs.service import TERMINAL, RunInput, create_run, event_rows, public_run, retry_run

router = APIRouter(prefix="/runs", tags=["运行"], dependencies=[Depends(require_admin)])


def get_run(db, run_id):
    row = db.get(Run, run_id)
    if not row:
        raise AppError("not_found", "运行记录不存在", 404)
    return row


@router.post("", status_code=202)
def create(body: RunInput, request: Request, db=Depends(get_db)):
    return create_run(db, request.app.state.settings, request.app.state.registry, body)


@router.get("")
def listing(offset: int = Query(default=0, ge=0), db=Depends(get_db)):
    return [
        public_run(row, False)
        for row in db.scalars(select(Run).order_by(Run.created_at.desc()).offset(offset).limit(50))
    ]


@router.get("/{run_id}")
def detail(run_id: str, db=Depends(get_db)):
    return public_run(get_run(db, run_id))


@router.post("/{run_id}/retry", status_code=202)
def retry(run_id: str, request: Request, db=Depends(get_db)):
    return retry_run(db, request.app.state.registry, get_run(db, run_id))


@router.get("/{run_id}/events")
def events(run_id: str, request: Request, after: int = Query(default=0, ge=0), db=Depends(get_db)):
    get_run(db, run_id)
    try:
        cursor = max(after, int(request.headers.get("last-event-id", "0")))
    except ValueError:
        raise AppError("invalid_cursor", "事件游标非法") from None
    token = token_hash(request.cookies.get(COOKIE, ""))
    sessions = request.app.state.sessions

    def poll(last):
        with sessions() as stream_db:
            auth = stream_db.get(Session, token)
            if not auth or auth.expires_at < now():
                return [], True, False
            row = get_run(stream_db, run_id)
            rows = event_rows(stream_db, run_id, last)
            return rows, row.status in TERMINAL and len(rows) < 100, True

    async def stream():
        last = cursor
        while not await request.is_disconnected():
            rows, done, authenticated = await run_in_threadpool(poll, last)
            if not authenticated:
                yield "event: auth_expired\ndata: {}\n\n"
                return
            for row in rows:
                last = row["id"]
                yield f"id: {last}\nevent: progress\ndata: {json.dumps(row, ensure_ascii=False)}\n\n"
            if done:
                yield "event: done\ndata: {}\n\n"
                return
            yield ": heartbeat\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-store", "X-Accel-Buffering": "no"},
    )

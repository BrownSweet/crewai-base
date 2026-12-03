from io import BytesIO

from fastapi import APIRouter, Depends, Request, Response, UploadFile
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import text

from crewai_base.api.deps import get_db, require_admin
from crewai_base.core.errors import AppError
from crewai_base.db.base import now
from crewai_base.modules.system.models import SystemConfig, WorkerState

router = APIRouter(tags=["系统"])


@router.get("/health")
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"ok": True, "database": "mysql", "crewai": "1.15.30"}


@router.get("/system/config")
def config(db=Depends(get_db)):
    row = db.get(SystemConfig, 1)
    return {"project_name": row.project_name if row else "CrewAI Base", "has_icon": bool(row and row.icon)}


@router.get("/system/icon")
def icon(db=Depends(get_db)):
    row = db.get(SystemConfig, 1)
    if not row or not row.icon:
        raise AppError("not_found", "未配置图标", 404)
    return Response(content=row.icon, media_type=row.icon_type, headers={"Cache-Control": "no-cache"})


class SystemInput(BaseModel):
    project_name: str = Field(min_length=1, max_length=80, pattern=r".*\S.*")


@router.put("/system/config", dependencies=[Depends(require_admin)])
def update(body: SystemInput, db=Depends(get_db)):
    row = db.get(SystemConfig, 1) or SystemConfig(id=1)
    row.project_name = body.project_name.strip()
    db.add(row)
    db.commit()
    return config(db)


@router.put("/system/icon", dependencies=[Depends(require_admin)])
async def upload_icon(file: UploadFile, db=Depends(get_db)):
    content = await file.read(1024 * 1024 + 1)
    await file.close()
    if len(content) > 1024 * 1024:
        raise AppError("icon_too_large", "图标最大 1 MB", 413)
    try:
        with Image.open(BytesIO(content)) as image:
            if image.width * image.height > 4_000_000:
                raise ValueError("large")
            image.thumbnail((256, 256))
            output = BytesIO()
            image.convert("RGBA").save(output, format="PNG")
    except Exception:
        raise AppError("invalid_icon", "请选择有效的 PNG、JPEG、WebP 或 ICO 图片") from None
    row = db.get(SystemConfig, 1) or SystemConfig(id=1)
    row.icon, row.icon_type = output.getvalue(), "image/png"
    db.add(row)
    db.commit()
    return {"ok": True}


@router.get("/system/worker", dependencies=[Depends(require_admin)])
def worker_status(db=Depends(get_db)):
    row = db.get(WorkerState, 1)
    alive = bool(row and now() - row.heartbeat_at < 15)
    return {
        "alive": alive,
        "heartbeat_at": row.heartbeat_at if row else None,
        "active_run_id": row.active_run_id if row else None,
    }


@router.get("/workflows", dependencies=[Depends(require_admin)])
def workflows(request: Request):
    return request.app.state.registry.catalog()

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import select

from crewai_base.api.deps import get_db, require_admin
from crewai_base.core.errors import AppError
from crewai_base.modules.models.models import ModelBinding, ModelProfile
from crewai_base.modules.models.service import ProfileInput, public_profile, read_key, save_profile, snapshot

router = APIRouter(prefix="/models", tags=["模型"], dependencies=[Depends(require_admin)])


@router.get("")
def profiles(db=Depends(get_db)):
    return [public_profile(row) for row in db.scalars(select(ModelProfile).order_by(ModelProfile.created_at))]


@router.post("", status_code=201)
def create(body: ProfileInput, request: Request, db=Depends(get_db)):
    return save_profile(db, request.app.state.settings, body)


@router.put("/{profile_id}")
def update(profile_id: str, body: ProfileInput, request: Request, db=Depends(get_db)):
    row = db.get(ModelProfile, profile_id)
    if not row:
        raise AppError("not_found", "模型配置不存在", 404)
    return save_profile(db, request.app.state.settings, body, row)


@router.post("/{profile_id}/test")
def test(profile_id: str, request: Request, db=Depends(get_db)):
    from crewai_base.ai.provider import complete

    row = db.get(ModelProfile, profile_id)
    if not row:
        raise AppError("not_found", "模型配置不存在", 404)
    key = read_key(db, request.app.state.settings, row.secret_id)
    complete(
        snapshot(row),
        key,
        [{"role": "user", "content": "Reply with OK."}],
        request.app.state.sessions,
        "connection_test",
        max_tokens=16,
    )
    return {"ok": True, "message": "模型已返回有效响应"}


class BindingInput(BaseModel):
    profile_id: str


@router.get("/bindings/all")
def bindings(db=Depends(get_db)):
    return {row.purpose: row.profile_id for row in db.scalars(select(ModelBinding))}


@router.put("/bindings/{purpose}")
def bind(purpose: str, body: BindingInput, request: Request, db=Depends(get_db)):
    if purpose not in {item.purpose for item in request.app.state.registry.values()}:
        raise AppError("invalid_purpose", "未知模型用途")
    if not db.get(ModelProfile, body.profile_id):
        raise AppError("not_found", "模型配置不存在", 404)
    db.merge(ModelBinding(purpose=purpose, profile_id=body.profile_id))
    db.commit()
    return {"ok": True}

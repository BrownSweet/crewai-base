from fastapi import Request

from crewai_base.core.errors import AppError
from crewai_base.core.security import COOKIE, token_hash
from crewai_base.db.base import now
from crewai_base.modules.auth.models import Session


def get_db(request: Request):
    with request.app.state.sessions() as db:
        yield db


def require_admin(request: Request):
    token = request.cookies.get(COOKIE)
    with request.app.state.sessions() as db:
        session = db.get(Session, token_hash(token)) if token else None
        if not session or session.expires_at < now():
            raise AppError("authentication_required", "请先登录", 401)
    return True

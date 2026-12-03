from secrets import compare_digest

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from crewai_base.api.deps import get_db, require_admin
from crewai_base.core.errors import AppError
from crewai_base.core.security import COOKIE, new_token, password_hash, token_hash
from crewai_base.db.base import now
from crewai_base.modules.auth.models import Admin, Session

router = APIRouter(prefix="/auth", tags=["认证"])


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=80, pattern=r"^[\w.@-]+$")
    password: str = Field(min_length=10, max_length=128)


class Setup(Credentials):
    bootstrap_token: str


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


@router.get("/status")
def status(request: Request, db=Depends(get_db)):
    token = request.cookies.get(COOKIE)
    session = db.get(Session, token_hash(token)) if token else None
    admin = db.get(Admin, 1)
    authenticated = bool(admin and session and session.expires_at > now())
    return {
        "configured": bool(admin),
        "authenticated": authenticated,
        "username": admin.username if authenticated else None,
    }


def login_response(request, response, db):
    token = new_token()
    settings = request.app.state.settings
    db.add(
        Session(token_hash=token_hash(token), admin_id=1, expires_at=now() + settings.session_hours * 3600)
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
        max_age=settings.session_hours * 3600,
    )
    return {"authenticated": True}


@router.post("/setup")
def setup(body: Setup, request: Request, response: Response, db=Depends(get_db)):
    if db.get(Admin, 1):
        raise AppError("already_configured", "管理员已初始化", 409)
    if not compare_digest(
        body.bootstrap_token, request.app.state.settings.bootstrap_token.get_secret_value()
    ):
        raise AppError("invalid_bootstrap", "初始化凭证无效", 403)
    db.add(Admin(id=1, username=body.username, password_hash=password_hash.hash(body.password)))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError("already_configured", "管理员已初始化", 409) from None
    return login_response(request, response, db)


@router.post("/login")
def login(body: Credentials, request: Request, response: Response, db=Depends(get_db)):
    admin = db.get(Admin, 1)
    # Always verify an Argon2 hash, including an unknown username.
    encoded = admin.password_hash if admin else request.app.state.dummy_password_hash
    valid = password_hash.verify(body.password, encoded)
    if not admin or not compare_digest(body.username, admin.username) or not valid:
        raise AppError("invalid_credentials", "账号或密码错误", 401)
    db.execute(delete(Session).where(Session.expires_at < now()))
    return login_response(request, response, db)


@router.post("/logout")
def logout(request: Request, response: Response, db=Depends(get_db)):
    db.execute(delete(Session).where(Session.token_hash == token_hash(request.cookies.get(COOKIE, ""))))
    db.commit()
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.put("/password", dependencies=[Depends(require_admin)])
def change_password(body: PasswordChange, response: Response, db=Depends(get_db)):
    admin = db.get(Admin, 1)
    if not password_hash.verify(body.current_password, admin.password_hash):
        raise AppError("invalid_password", "当前密码错误", 403)
    admin.password_hash = password_hash.hash(body.new_password)
    db.execute(delete(Session))
    db.commit()
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}

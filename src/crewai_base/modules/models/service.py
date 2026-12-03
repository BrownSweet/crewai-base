from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

from crewai_base.core.errors import AppError
from crewai_base.core.security import cipher
from crewai_base.modules.models.models import ModelProfile, Secret


class ProfileInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    base_url: str = Field(max_length=500)
    model: str = Field(min_length=1, max_length=120)
    api_key: str | None = Field(default=None, max_length=4096)
    timeout_seconds: float = Field(default=120, ge=5, le=600)
    input_price: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    output_price: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @field_validator("name", "model")
    @classmethod
    def strip_text(cls, value):
        if not value.strip():
            raise ValueError("不能为空")
        return value.strip()

    @field_validator("base_url")
    @classmethod
    def check_url(cls, value):
        value = value.strip().rstrip("/")
        url = urlsplit(value)
        if (
            url.scheme not in {"http", "https"}
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise ValueError("请提供无凭据、查询参数的 http(s) API 根地址，例如 https://api.example.com/v1")
        return value


def public_profile(profile):
    return {
        "id": profile.id,
        "name": profile.name,
        "base_url": profile.base_url,
        "model": profile.model,
        "has_key": True,
        "timeout_seconds": profile.timeout_seconds,
        "input_price": profile.input_price,
        "output_price": profile.output_price,
    }


def save_profile(db, settings, body, profile=None):
    values = body.model_dump(exclude={"api_key"})
    if body.api_key and body.api_key.strip():
        secret = Secret(ciphertext=cipher(settings).encrypt(body.api_key.strip().encode()).decode())
        db.add(secret)
        db.flush()
        values["secret_id"] = secret.id
    elif profile is None:
        raise AppError("key_required", "新增模型必须填写 API Key")
    if profile is None:
        profile = ModelProfile(**values)
        db.add(profile)
    else:
        for name, value in values.items():
            setattr(profile, name, value)
    db.commit()
    return public_profile(profile)


def snapshot(profile):
    return public_profile(profile)


def read_key(db, settings, secret_id):
    secret = db.get(Secret, secret_id)
    if not secret:
        raise AppError("credential_missing", "模型凭据不可用")
    return cipher(settings).decrypt(secret.ciphertext.encode()).decode()

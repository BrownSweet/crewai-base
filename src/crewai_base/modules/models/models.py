from sqlalchemy import Double, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crewai_base.db.base import Base, new_id, now


class Secret(Base):
    __tablename__ = "model_secrets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    ciphertext: Mapped[str] = mapped_column(Text)


class ModelProfile(Base):
    __tablename__ = "model_profiles"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(80))
    base_url: Mapped[str] = mapped_column(String(500))
    model: Mapped[str] = mapped_column(String(120))
    secret_id: Mapped[str] = mapped_column(ForeignKey("model_secrets.id"))
    timeout_seconds: Mapped[float] = mapped_column(Double, default=120)
    input_price: Mapped[float | None] = mapped_column(Double)
    output_price: Mapped[float | None] = mapped_column(Double)
    created_at: Mapped[float] = mapped_column(Double, default=now)


class ModelBinding(Base):
    __tablename__ = "model_bindings"
    purpose: Mapped[str] = mapped_column(String(80), primary_key=True)
    profile_id: Mapped[str] = mapped_column(ForeignKey("model_profiles.id"))

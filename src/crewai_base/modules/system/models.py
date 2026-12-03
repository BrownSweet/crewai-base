from sqlalchemy import Double, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from crewai_base.db.base import Base


class SystemConfig(Base):
    __tablename__ = "system_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    project_name: Mapped[str] = mapped_column(String(80), default="CrewAI Base")
    icon: Mapped[bytes | None] = mapped_column(LargeBinary)
    icon_type: Mapped[str | None] = mapped_column(String(40))


class WorkerState(Base):
    __tablename__ = "worker_state"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    heartbeat_at: Mapped[float] = mapped_column(Double, default=0)
    active_run_id: Mapped[str | None] = mapped_column(String(36))

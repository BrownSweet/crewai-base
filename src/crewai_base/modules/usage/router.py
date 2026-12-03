from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select

from crewai_base.api.deps import get_db, require_admin
from crewai_base.modules.usage.models import Usage
from crewai_base.modules.usage.service import public_usage

router = APIRouter(prefix="/usage", tags=["用量"], dependencies=[Depends(require_admin)])


@router.get("")
def listing(offset: int = Query(default=0, ge=0), run_id: str | None = None, db=Depends(get_db)):
    statement = select(Usage)
    if run_id:
        statement = statement.where(Usage.run_id == run_id)
    rows = db.scalars(statement.order_by(Usage.created_at.desc()).offset(offset).limit(50))
    total, cost, missing = db.execute(
        select(
            func.count(Usage.id),
            func.sum(Usage.estimated_cost),
            func.sum(case((Usage.estimated_cost.is_(None), 1), else_=0)),
        ).where(Usage.run_id == run_id if run_id else True)
    ).one()
    return {
        "items": [public_usage(row) for row in rows],
        "total_calls": total,
        "known_cost": cost,
        "unknown_cost_calls": missing or 0,
        "currency": "USD",
    }

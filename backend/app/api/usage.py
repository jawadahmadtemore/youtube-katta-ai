"""Usage: list usage records and totals (cost tracking)."""
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.user import User
from ..models.youtube import UsageRecord

router = APIRouter(prefix="/usage", tags=["usage"])

@router.get("")
def list_usage(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(UsageRecord).filter_by(organization_id=user.organization_id).order_by(UsageRecord.id.desc()).limit(100).all()
    total = db.query(func.coalesce(func.sum(UsageRecord.cost_usd), 0.0)).filter_by(organization_id=user.organization_id).scalar() or 0.0
    return {"total_cost_usd": round(float(total), 4),
            "records": [{"id": r.id, "provider": r.provider, "model": r.model, "units": r.units, "unit_type": r.unit_type, "cost_usd": r.cost_usd} for r in rows]}

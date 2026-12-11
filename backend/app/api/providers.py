"""AI providers: list configured providers, test one (mock-safe)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.user import User
from ..models.youtube import AiProvider
from ..providers.llm import MockLLMProvider, get_llm_provider
from ..schemas.project import ProviderOut

router = APIRouter(prefix="/providers", tags=["providers"])

@router.get("", response_model=list[ProviderOut])
def list_providers(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(AiProvider).filter_by(organization_id=user.organization_id).all()

@router.post("", response_model=ProviderOut, status_code=201)
def add_provider(payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = AiProvider(organization_id=user.organization_id, name=payload["name"], kind=payload["kind"],
                   model=payload.get("model", ""), priority=payload.get("priority", 1))
    db.add(p); db.commit(); db.refresh(p)
    return p

@router.post("/{provider_id}/test")
async def test_provider(provider_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = db.query(AiProvider).filter_by(id=provider_id, organization_id=user.organization_id).first()
    if not p: raise HTTPException(status_code=404, detail="Provider not found")
    if p.kind == "llm":
        llm = MockLLMProvider() if p.name == "mock" else get_llm_provider(p.name, api_key="")
        try:
            result = await llm.complete("Say OK.", system="Test")
            return {"provider": p.name, "ok": True, "sample": result.text[:200], "cost_usd": result.cost_usd}
        except Exception as exc:
            return {"provider": p.name, "ok": False, "error": str(exc)}
    return {"provider": p.name, "ok": True, "note": "Non-LLM provider test not implemented; configuration stored."}

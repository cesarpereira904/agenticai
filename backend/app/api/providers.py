from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import ModelProviderConfig
from app.models.registry import ModelRegistry


router = APIRouter(prefix="/providers", tags=["providers"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ProviderUpdate(BaseModel):
    name: str | None = None
    provider_type: str | None = None
    model: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    enabled: bool | None = None


class ProviderCreate(BaseModel):
    name: str
    provider_type: str
    model: str
    base_url: str | None = None
    api_key: str | None = None
    enabled: bool = True


@router.get("")
def list_providers(db: Session = Depends(get_db)):
    providers = db.query(ModelProviderConfig).all()

    return [
        {
            "id": provider.id,
            "name": provider.name,
            "provider_type": provider.provider_type,
            "model": provider.model,
            "base_url": provider.base_url,
            "enabled": provider.enabled,
            "api_key_configured": bool(provider.api_key),
        }
        for provider in providers
    ]


@router.post("")
def create_provider(
    payload: ProviderCreate,
    db: Session = Depends(get_db),
):
    provider = ModelProviderConfig(
        name=payload.name,
        provider_type=payload.provider_type,
        model=payload.model,
        base_url=payload.base_url,
        api_key=payload.api_key,
        enabled=payload.enabled,
    )

    db.add(provider)
    db.commit()
    db.refresh(provider)

    return {
        "id": provider.id,
        "name": provider.name,
        "provider_type": provider.provider_type,
        "model": provider.model,
        "base_url": provider.base_url,
        "enabled": provider.enabled,
        "api_key_configured": bool(provider.api_key),
    }


@router.put("/{provider_id}")
def update_provider(
    provider_id: int,
    payload: ProviderUpdate,
    db: Session = Depends(get_db),
):
    provider = (
        db.query(ModelProviderConfig)
        .filter(ModelProviderConfig.id == provider_id)
        .first()
    )

    if not provider:
        raise HTTPException(
            status_code=404,
            detail="Provider not found",
        )

    updates = payload.model_dump(exclude_unset=True)

    for key, value in updates.items():
        setattr(provider, key, value)

    db.commit()
    db.refresh(provider)

    return {
        "id": provider.id,
        "name": provider.name,
        "provider_type": provider.provider_type,
        "model": provider.model,
        "base_url": provider.base_url,
        "enabled": provider.enabled,
        "api_key_configured": bool(provider.api_key),
    }


@router.delete("/{provider_id}")
def delete_provider(
    provider_id: int,
    db: Session = Depends(get_db),
):
    provider = (
        db.query(ModelProviderConfig)
        .filter(ModelProviderConfig.id == provider_id)
        .first()
    )

    if not provider:
        raise HTTPException(
            status_code=404,
            detail="Provider not found",
        )

    db.delete(provider)
    db.commit()

    return {"deleted": True}


@router.post("/active/test")
def test_active_provider(
    db: Session = Depends(get_db),
):
    try:
        model = ModelRegistry.get_active_model(db)

        response = model.invoke(
            "Respond with exactly: ACTIVE_PROVIDER_OK"
        )

        return {
            "success": True,
            "response": response.content,
        }

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
        }


@router.post("/{provider_id}/test")
def test_provider(
    provider_id: int,
    db: Session = Depends(get_db),
):
    try:
        model = ModelRegistry.get_model(
            provider_id=provider_id,
            db=db,
        )

        response = model.invoke(
            "Respond with exactly: PROVIDER_OK"
        )

        return {
            "success": True,
            "response": response.content,
        }

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
        }


@router.post("/{provider_id}/activate")
def activate_provider(
    provider_id: int,
    db: Session = Depends(get_db),
):
    provider = (
        db.query(ModelProviderConfig)
        .filter(ModelProviderConfig.id == provider_id)
        .first()
    )

    if provider is None:
        raise HTTPException(
            status_code=404,
            detail="Provider not found",
        )

    if not provider.enabled:
        raise HTTPException(
            status_code=400,
            detail="Provider is disabled",
        )

    db.query(ModelProviderConfig).update(
        {"enabled": False}
    )

    provider.enabled = True

    db.commit()
    db.refresh(provider)

    return {
        "active_provider_id": provider.id,
        "name": provider.name,
        "provider_type": provider.provider_type,
        "model": provider.model,
    }

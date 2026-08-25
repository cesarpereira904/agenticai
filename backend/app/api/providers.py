from fastapi import APIRouter, Depends, HTTPException
import requests
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import ModelProviderConfig
from app.models.registry import ModelRegistry
from app.db.init import ensure_provider_identity_index, reconcile_model_providers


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


def serialize_provider(provider: ModelProviderConfig) -> dict:
    return {
        "id": provider.id,
        "name": provider.name,
        "provider_type": provider.provider_type,
        "model": provider.model,
        "base_url": provider.base_url,
        "enabled": provider.enabled,
        "api_key_configured": bool(provider.api_key),
    }

def _normalize_provider_payload(
    provider_type: str,
    model: str,
    base_url: str | None,
) -> tuple[str, str, str]:
    normalized_provider_type = provider_type.strip()
    normalized_model = model.strip()
    normalized_base_url = ModelRegistry.normalize_base_url(
        base_url
    )
    if normalized_provider_type == "ollama" and not normalized_base_url:
        normalized_base_url = "http://ollama:11434"
    return (
        normalized_provider_type,
        normalized_model,
        normalized_base_url,
    )


def _find_existing_provider(
    db: Session,
    *,
    provider_type: str,
    model: str,
    base_url: str,
    enabled_only: bool = False,
) -> ModelProviderConfig | None:
    return ModelRegistry.find_provider_by_identity(
        db=db,
        provider_type=provider_type,
        model=model,
        base_url=base_url,
        enabled_only=enabled_only,
    )

def sync_ollama_models(db: Session):
    reconcile_model_providers(db)
    ensure_provider_identity_index(db)
    base_url = "http://ollama:11434"

    try:
        response = requests.get(
            f"{base_url.rstrip('/')}/api/tags",
            timeout=5,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException:
        return

    for model_info in payload.get("models", []):
        model_name = model_info.get("name")
        if not model_name:
            continue

        _, normalized_model, normalized_base_url = (
            _normalize_provider_payload(
                "ollama",
                model_name,
                base_url,
            )
        )
        existing = _find_existing_provider(
            db,
            provider_type="ollama",
            model=normalized_model,
            base_url=normalized_base_url,
        )

        if existing:
            continue

        db.add(
            ModelProviderConfig(
                name=f"Local {model_name}",
                provider_type="ollama",
                model=normalized_model,
                base_url=normalized_base_url,
                enabled=True,
            )
        )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        reconcile_model_providers(db)

@router.get("")
def list_providers(db: Session = Depends(get_db)):
    sync_ollama_models(db)
    providers = db.query(ModelProviderConfig).all()

    return [serialize_provider(provider) for provider in providers]


@router.post("")
def create_provider(
    payload: ProviderCreate,
    db: Session = Depends(get_db),
):
    reconcile_model_providers(db)
    ensure_provider_identity_index(db)
    provider_type, model, base_url = _normalize_provider_payload(
        payload.provider_type,
        payload.model,
        payload.base_url,
    )
    existing = _find_existing_provider(
        db,
        provider_type=provider_type,
        model=model,
        base_url=base_url,
    )

    if existing is not None:
        if payload.name:
            existing.name = payload.name
        existing.api_key = payload.api_key
        existing.enabled = payload.enabled
        db.commit()
        db.refresh(existing)
        return serialize_provider(existing)

    provider = ModelProviderConfig(
        name=payload.name,
        provider_type=provider_type,
        model=model,
        base_url=base_url,
        api_key=payload.api_key,
        enabled=payload.enabled,
    )

    db.add(provider)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Provider already exists",
        ) from exc
    db.refresh(provider)

    return serialize_provider(provider)


@router.put("/{provider_id}")
def update_provider(
    provider_id: int,
    payload: ProviderUpdate,
    db: Session = Depends(get_db),
):
    reconcile_model_providers(db)
    ensure_provider_identity_index(db)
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

    next_provider_type, next_model, next_base_url = (
        _normalize_provider_payload(
            updates.get("provider_type", provider.provider_type),
            updates.get("model", provider.model),
            updates.get("base_url", provider.base_url),
        )
    )
    existing = _find_existing_provider(
        db,
        provider_type=next_provider_type,
        model=next_model,
        base_url=next_base_url,
    )

    if existing is not None and existing.id != provider.id:
        raise HTTPException(
            status_code=409,
            detail="Provider already exists",
        )

    updates["provider_type"] = next_provider_type
    updates["model"] = next_model
    updates["base_url"] = next_base_url

    for key, value in updates.items():
        setattr(provider, key, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Provider already exists",
        ) from exc
    db.refresh(provider)

    return serialize_provider(provider)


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

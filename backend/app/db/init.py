import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import Base, SessionLocal, engine
from app.db.models import (
    Connection,
    ConnectionCredential,
    ModelProviderConfig,
    OAuthState,
    WorkflowNode,
)
from app.models.registry import ModelRegistry


def reconcile_model_providers(db: Session):
    providers = (
        db.query(ModelProviderConfig)
        .order_by(ModelProviderConfig.id)
        .all()
    )
    canonical_by_identity: dict[tuple[str, str, str], ModelProviderConfig] = {}
    duplicate_ids: dict[int, int] = {}

    for provider in providers:
        identity = (
            provider.provider_type,
            provider.model,
            ModelRegistry.normalize_base_url(
                provider.base_url
            ),
        )
        canonical = canonical_by_identity.get(identity)
        if canonical is None:
            canonical_by_identity[identity] = provider
            if provider.base_url != identity[2]:
                provider.base_url = identity[2]
            continue
        duplicate_ids[provider.id] = canonical.id

    if duplicate_ids:
        workflow_nodes = (
            db.query(WorkflowNode)
            .order_by(WorkflowNode.id)
            .all()
        )
        for node in workflow_nodes:
            try:
                configuration = json.loads(node.configuration or "{}")
            except json.JSONDecodeError:
                continue

            provider_id = configuration.get("provider_id")
            if provider_id not in duplicate_ids:
                continue

            replacement_id = duplicate_ids[provider_id]
            configuration["provider_id"] = replacement_id
            replacement = db.query(ModelProviderConfig).filter(
                ModelProviderConfig.id == replacement_id
            ).first()
            if replacement is not None:
                configuration["provider_type"] = replacement.provider_type
                configuration["provider_model"] = replacement.model
                configuration["provider_base_url"] = (
                    ModelRegistry.normalize_base_url(
                        replacement.base_url
                    )
                )
            node.configuration = json.dumps(configuration)

        for duplicate_id in duplicate_ids:
            duplicate = db.query(ModelProviderConfig).filter(
                ModelProviderConfig.id == duplicate_id
            ).first()
            if duplicate is not None:
                db.delete(duplicate)

    db.flush()


def ensure_provider_identity_index(db: Session):
    bind = db.get_bind()
    if bind is None:
        return
    bind.execute(
        text(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "uq_model_providers_identity "
            "ON model_providers (provider_type, model, base_url)"
        )
    )


def init_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        reconcile_model_providers(db)
        ensure_provider_identity_index(db)
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    init_database()
    print("Database initialized successfully.")

from sqlalchemy import Boolean, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class ModelProviderConfig(Base):
    __tablename__ = "model_providers"
    __table_args__ = (
        UniqueConstraint(
            "provider_type",
            "model",
            "base_url",
            name="uq_model_providers_identity",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    name: Mapped[str] = mapped_column(String(100))
    provider_type: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(150))
    base_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )
    api_key: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )


class Workflow(Base):
    __tablename__ = "workflows"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    name: Mapped[str] = mapped_column(
        String(200),
    )

    description: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    active: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    definition: Mapped[str] = mapped_column(
        String,
        default='{"nodes":[],"edges":[]}',
    )


class WorkflowNode(Base):
    __tablename__ = "workflow_nodes"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    workflow_id: Mapped[int] = mapped_column(
        nullable=False,
    )

    node_id: Mapped[str] = mapped_column(
        String(100),
    )

    node_type: Mapped[str] = mapped_column(
        String(100),
    )

    configuration: Mapped[str] = mapped_column(
        String,
        default="{}",
    )

    position_x: Mapped[float] = mapped_column(
        default=0,
    )

    position_y: Mapped[float] = mapped_column(
        default=0,
    )


class WorkflowEdge(Base):
    __tablename__ = "workflow_edges"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    workflow_id: Mapped[int] = mapped_column(
        nullable=False,
    )

    source_node: Mapped[str] = mapped_column(
        String(100),
    )

    target_node: Mapped[str] = mapped_column(
        String(100),
    )

    configuration: Mapped[str] = mapped_column(
        String,
        default="{}",
    )


class WorkflowMemory(Base):
    __tablename__ = "workflow_memory"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    workflow_id: Mapped[int] = mapped_column(
        nullable=False,
    )

    conversation_id: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )


class Connection(Base):
    __tablename__ = "connections"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    connector_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    display_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="disconnected",
        nullable=False,
    )

    connection_metadata: Mapped[str] = mapped_column(
        "metadata",
        String,
        default="{}",
        nullable=False,
    )


class ConnectionCredential(Base):
    __tablename__ = "connection_credentials"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    connection_id: Mapped[int] = mapped_column(
        nullable=False,
    )

    encrypted_data: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )


class OAuthState(Base):
    __tablename__ = "oauth_states"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    state: Mapped[str] = mapped_column(
        String(200),
        unique=True,
        nullable=False,
    )

    connector_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    expires_at: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    used: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

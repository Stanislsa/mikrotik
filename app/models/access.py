# Imports pour les modèles d'accès et audit
from datetime import datetime, timezone
from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.user import now_utc


class AccessException(Base):
    """
    Exception temporaire aux règles d'accès.
    
    Peut s'appliquer à un utilisateur OU un groupe (XOR).
    Action: 'allow' (autorise temporairement) ou 'deny' (refuse temporairement).
    Les exceptions deny ont priorité sur les exceptions allow.
    Bornes temporelles obligatoires avec raison documentée.
    """
    __tablename__ = "access_exceptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(10))
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    user: Mapped["User | None"] = relationship(foreign_keys=[user_id])
    group: Mapped["Group | None"] = relationship()
    __table_args__ = (
        CheckConstraint("(user_id IS NULL) <> (group_id IS NULL)", name="ck_exception_one_scope"),
        CheckConstraint("action IN ('allow', 'deny')", name="ck_exception_action"),
        CheckConstraint("valid_from < valid_until", name="ck_exception_time_order"),
    )


class AccessSession(Base):
    """
    Session d'accès réseau d'un utilisateur.
    
    États:
    - pending: décision en cours, pas encore confirmée par le routeur
    - active: accès confirmé et actif sur le réseau
    - revoked: accès révoqué (fin de créneau ou révocation manuelle)
    - closed: session terminée sans confirmation réseau
    - revoke_pending: révocation demandée mais non confirmée par le routeur
    
    decision: décision métier (allowed/denied)
    network_result: résultat de l'adaptateur réseau (confirmed/unconfirmed)
    router_ref: référence de la session sur le routeur MikroTik
    """
    __tablename__ = "access_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    router_ref: Mapped[str | None] = mapped_column(String(160), nullable=True)
    network_session_id: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    nas_identifier: Mapped[str | None] = mapped_column(String(160), nullable=True)
    nas_ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    input_octets: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    output_octets: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    accounting_session_time: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_accounting_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acct_terminate_cause: Mapped[str | None] = mapped_column(String(80), nullable=True)
    client_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    mac_address: Mapped[str | None] = mapped_column(String(17), nullable=True)
    decision: Mapped[str] = mapped_column(String(20), default="pending")
    network_result: Mapped[str] = mapped_column(String(20), default="unconfirmed")
    close_reason: Mapped[str] = mapped_column(String(200), default="")
    user: Mapped["User"] = relationship()
    __table_args__ = (
        Index("ix_sessions_status_started", "status", "started_at"),
        Index("uq_access_sessions_nas_network_session", "nas_identifier", "network_session_id", unique=True),
    )


class AccessEvent(Base):
    """
    Journal d'audit des événements d'accès.
    
    Types d'événements: login, session_security_revocation, etc.
    Ne stocke PAS de secrets (mots de passe, tokens réseau).
    Permet la traçabilité et l'audit de conformité.
    """
    __tablename__ = "access_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("access_sessions.id", ondelete="SET NULL"), index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    result: Mapped[str] = mapped_column(String(30))
    reason: Mapped[str] = mapped_column(String(200), default="")
    correlation_id: Mapped[str] = mapped_column(String(64), default="")
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)
    __table_args__ = (Index("uq_access_events_correlation_id", "correlation_id", unique=True, postgresql_where=text("correlation_id <> ''"), sqlite_where=text("correlation_id <> ''")),)

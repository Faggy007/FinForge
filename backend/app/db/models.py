from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), index=True)
    date: Mapped[str] = mapped_column(String(10), index=True)
    type: Mapped[str] = mapped_column(String(16))  # INCOME | EXPENSE
    title: Mapped[str] = mapped_column(String(255))
    amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(8), default="RUB")
    category: Mapped[str] = mapped_column(String(64), default="OTHER")
    source: Mapped[str] = mapped_column(String(64))
    financial_layer: Mapped[str] = mapped_column(String(32))
    requirement: Mapped[str] = mapped_column(String(32), default="PLANNED")
    flexibility: Mapped[str] = mapped_column(String(32), default="MOVABLE")
    match_status: Mapped[str] = mapped_column(String(32), default="POTENTIAL")
    matched_amount: Mapped[int] = mapped_column(Integer, default=0)
    recurrence_template_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    counterparty_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class EventMatch(Base):
    __tablename__ = "event_matches"
    __table_args__ = (UniqueConstraint("event_id", "transaction_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_id: Mapped[str] = mapped_column(String(64), index=True)
    transaction_id: Mapped[str] = mapped_column(String(64))
    matched_amount: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FeedEvent(Base):
    __tablename__ = "feed_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), index=True)
    type: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    requires_action: Mapped[bool] = mapped_column(Boolean, default=False)
    target_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SyncState(Base):
    __tablename__ = "sync_state"

    organization_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    seeded: Mapped[bool] = mapped_column(Boolean, default=False)


class FinancingIntent(Base):
    __tablename__ = "financing_intents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), index=True)
    purpose: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text, default="")
    requested_amount: Mapped[int] = mapped_column(Integer)
    desired_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    desired_term_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    project_cost: Mapped[int | None] = mapped_column(Integer, nullable=True)
    own_contribution: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="USER")
    status: Mapped[str] = mapped_column(String(32), default="READY_FOR_SELECTION")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FinancingRecommendation(Base):
    __tablename__ = "financing_recommendations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(64))
    alarm_level: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(255))
    purpose: Mapped[str] = mapped_column(String(64), default="CASH_GAP")
    suggested_amount: Mapped[int] = mapped_column(Integer, default=0)
    suggested_term_months: Mapped[int] = mapped_column(Integer, default=1)
    gap_days: Mapped[int] = mapped_column(Integer, default=0)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FinancingSelection(Base):
    __tablename__ = "financing_selections"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), index=True)
    recommendation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    intent_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    purpose: Mapped[str] = mapped_column(String(64))
    requested_amount: Mapped[int] = mapped_column(Integer)
    options_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FinancingSimulation(Base):
    __tablename__ = "financing_simulations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), index=True)
    product_code: Mapped[str] = mapped_column(String(64))
    product_name: Mapped[str] = mapped_column(String(255), default="")
    amount: Mapped[int] = mapped_column(Integer)
    term_months: Mapped[int] = mapped_column(Integer, default=1)
    quote_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    option_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class LoanApplication(Base):
    __tablename__ = "loan_applications"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(64), default="DRAFT", index=True)
    source: Mapped[str] = mapped_column(String(64), default="EXPRESS")
    product_code: Mapped[str] = mapped_column(String(64))
    product_name: Mapped[str] = mapped_column(String(255), default="")
    purpose: Mapped[str] = mapped_column(String(64), default="CASH_GAP")
    purpose_description: Mapped[str] = mapped_column(Text, default="")
    amount: Mapped[int] = mapped_column(Integer)
    term_months: Mapped[int] = mapped_column(Integer, default=1)
    term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quote_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    simulation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    consent_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    consent_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    company_check_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bureau_report_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    external_application_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decision_json: Mapped[str] = mapped_column(Text, default="{}")
    offer_json: Mapped[str] = mapped_column(Text, default="{}")
    signed: Mapped[bool] = mapped_column(Boolean, default=False)
    issued: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

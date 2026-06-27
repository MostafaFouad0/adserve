import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import String, Numeric, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.models.db.common import Base


class Impression(Base):
    __tablename__ = "impressions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    publisher_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    country: Mapped[str] = mapped_column(String, nullable=False)
    device: Mapped[str] = mapped_column(String, nullable=False)
    interests: Mapped[list] = mapped_column(JSONB, nullable=False)
    cost: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    served_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_impressions_campaign_id", "campaign_id"),
        Index("ix_impressions_publisher_id", "publisher_id"),
    )

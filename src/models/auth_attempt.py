"""Shared, bounded-window credential-attempt counters; no raw identifiers."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class AuthAttempt(Base):
    __tablename__ = "auth_attempts"
    __table_args__ = (CheckConstraint("attempts > 0", name="attempts_positive"),)

    bucket: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True, index=True
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False)

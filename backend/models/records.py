from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .users import User
    from .locations import Location
from datetime import date, datetime
from sqlalchemy import (
    Text,
    String,
    Float,
    SmallInteger,
    Date,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Record(Base):
    __tablename__ = "records"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id", ondelete="RESTRICT"), nullable=False
    )

    title: Mapped[str] = mapped_column(Text, nullable=False)

    visited_at: Mapped[date] = mapped_column(Date, nullable=False)

    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    notes: Mapped[str] = mapped_column(Text, nullable=False)

    elevation: Mapped[float | None] = mapped_column(Float, nullable=True)

    temp: Mapped[float | None] = mapped_column(Float, nullable=True)

    wind_speed: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_records_rating_1_5"),
    )

    user: Mapped["User"] = relationship(back_populates="records")

    location: Mapped["Location"] = relationship(back_populates="records")

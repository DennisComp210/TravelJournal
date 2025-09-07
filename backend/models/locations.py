from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .records import Record
from sqlalchemy import String, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(primary_key=True)

    city: Mapped[str] = mapped_column(String, nullable=False)

    country: Mapped[str] = mapped_column(String, nullable=False)

    lat: Mapped[float] = mapped_column(Float, nullable=False)

    lon: Mapped[float] = mapped_column(Float, nullable=False)

    records: Mapped[list["Record"]] = relationship(back_populates="location")

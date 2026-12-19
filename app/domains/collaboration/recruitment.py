"""HN-001-003. Only bands with a recruitment plan opt into the member directory."""

from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.database.mixins import TimestampMixin


class BandPlan(Base):
    __tablename__ = "band_plans"
    band_id: Mapped[int] = mapped_column(
        ForeignKey("band.id", ondelete="CASCADE"), primary_key=True
    )
    purpose: Mapped[str] = mapped_column(String(32))
    practice: Mapped[str] = mapped_column(String(100))
    venue: Mapped[str] = mapped_column(String(32))
    payment: Mapped[str] = mapped_column(String(32))
    closed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")


class BandSeat(Base):
    __tablename__ = "band_seats"
    __table_args__ = (UniqueConstraint("band_id", "id", name="uq_band_seat"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    band_id: Mapped[int] = mapped_column(ForeignKey("band_plans.band_id", ondelete="CASCADE"))
    instrument_id: Mapped[UUID] = mapped_column(ForeignKey("instruments.id"), index=True)


class BandReply(Base, TimestampMixin):
    __tablename__ = "band_replies"
    __table_args__ = (
        ForeignKeyConstraint(
            ["band_id", "seat_id"],
            ["band_seats.band_id", "band_seats.id"],
            ondelete="CASCADE",
            name="fk_reply_seat",
        ),
        UniqueConstraint("band_id", "user_id", name="uq_band_participant"),
        CheckConstraint(
            "status IN ('applied','invited','accepted','declined','filled','cancelled')",
            name="ck_reply_state",
        ),
        Index(
            "uq_occupied_seat",
            "seat_id",
            unique=True,
            postgresql_where=text("status = 'accepted'"),
            sqlite_where=text("status = 'accepted'"),
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    band_id: Mapped[int]
    seat_id: Mapped[int]
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16))

"""HN-001-003: additive recruitment tables. Never publish legacy bands implicitly."""

from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision = "band_plans_20261219"
down_revision = "pg_city_slug_20261026"
branch_labels = None
depends_on = None

CATALOG = (
    "گیتار",
    "گیتار الکتریک",
    "گیتار بیس",
    "پیانو",
    "کیبورد",
    "درامز",
    "کاخن",
    "ویولن",
    "ویولنسل",
    "تار",
    "سه‌تار",
    "سنتور",
    "دف",
    "تنبک",
    "کمانچه",
    "نی",
    "عود",
    "قانون",
    "فلوت",
    "ساکسیفون",
    "ترومپت",
    "سازدهنی",
)


def upgrade():
    op.create_table(
        "band_plans",
        sa.Column(
            "band_id", sa.Integer(), sa.ForeignKey("band.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("purpose", sa.String(32), nullable=False),
        sa.Column("practice", sa.String(100), nullable=False),
        sa.Column("venue", sa.String(32), nullable=False),
        sa.Column("payment", sa.String(32), nullable=False),
        sa.Column("closed", sa.Boolean(), nullable=False, server_default="0"),
    )
    op.create_table(
        "band_seats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "band_id",
            sa.Integer(),
            sa.ForeignKey("band_plans.band_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("instrument_id", sa.Uuid(), sa.ForeignKey("instruments.id"), nullable=False),
        sa.UniqueConstraint("band_id", "id", name="uq_band_seat"),
    )
    op.create_index("ix_band_seats_instrument_id", "band_seats", ["instrument_id"])
    op.create_table(
        "band_replies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("band_id", sa.Integer(), nullable=False),
        sa.Column("seat_id", sa.Integer(), nullable=False),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["band_id", "seat_id"],
            ["band_seats.band_id", "band_seats.id"],
            name="fk_reply_seat",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("band_id", "user_id", name="uq_band_participant"),
        sa.CheckConstraint(
            "status IN ('applied','invited','accepted','declined','filled','cancelled')",
            name="ck_reply_state",
        ),
    )
    op.create_index("ix_band_replies_user_id", "band_replies", ["user_id"])
    op.create_index(
        "uq_occupied_seat",
        "band_replies",
        ["seat_id"],
        unique=True,
        sqlite_where=sa.text("status = 'accepted'"),
        postgresql_where=sa.text("status = 'accepted'"),
    )
    instruments = sa.table(
        "instruments", sa.column("id", sa.Uuid()), sa.column("name", sa.String())
    )
    existing = set(op.get_bind().scalars(sa.select(instruments.c.name)))
    missing = [{"id": uuid4(), "name": name} for name in CATALOG if name not in existing]
    if missing:
        op.bulk_insert(instruments, missing)


def downgrade():
    # Keep catalog entries and parent bands: both may be referenced independently.
    op.drop_table("band_replies")
    op.drop_table("band_seats")
    op.drop_table("band_plans")

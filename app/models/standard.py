"""Hardware standard model (§6.9).

A named level of a published standard: a motherboard form factor, a DDR speed
grade, an 80 Plus level, an M.2 key, a PSU form factor, a PCIe generation.
Unscored.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Standard(SQLModel, table=True):
    """One entry of a hardware standard (e.g. Mini-ITX, DDR4-3200, 80 Plus Gold)."""

    __tablename__ = "standards"

    id: int | None = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)
    name: str
    # Which standard the entry belongs to; also its folder: standard/<kind>/<slug>.json.
    kind: str = Field(index=True)
    aliases: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # Kind-specific values, as the record states them. Each kind has its own
    # keys, so they are kept as one object; a value no source states is null.
    specs: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Meta
    verified: bool = False
    source_urls: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

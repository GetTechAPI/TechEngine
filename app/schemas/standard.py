"""Hardware standard response schema (§6.9). Standards are unscored (no ``score`` field)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class StandardRead(BaseModel):
    """Full standard detail response."""

    id: int
    slug: str
    name: str
    kind: str
    aliases: list[str]
    specs: dict[str, Any]
    verified: bool
    source_urls: list[str]
    created_at: datetime
    updated_at: datetime
    url: str

from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import Optional, Any

class PainPoint(BaseModel):
    source_id: str
    source: str
    segment: str  # "bottom", "middle", or "elite"
    domain: str   # closed taxonomy: finance, technology, health, etc.
    subdomain: Optional[str] = None
    title: str
    body: str
    dedup_hash: str
    llm_status: str = "pending"
    metadata: dict[str, Any] = Field(default_factory=dict)
    sentiment_score: Optional[float] = None
    category: Optional[str] = None
    urgency: Optional[str] = None
    confidence: Optional[float] = None
    themes: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

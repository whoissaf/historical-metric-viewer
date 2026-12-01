from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class AuditMeta:
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int
    cost_usd: float
    timestamp: datetime
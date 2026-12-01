from datetime import datetime

from pydantic import BaseModel, Field


class PainPoint(BaseModel):
    """Representasi seragam 1 keluhan mentah dari sumber mana pun."""

    source: str = Field(..., description="reddit | playstore | g2 | ...")
    source_id: str = Field(..., description="ID unik di sumber asalnya")
    subreddit: str | None = None
    title: str = ""
    body: str = ""
    url: str = ""
    score: int = 0
    num_comments: int = 0
    created_utc: datetime
    author: str | None = None

"""Hacker News scraper — Firebase API publik, nol kredensial.

Endpoint:
  https://hacker-news.firebaseio.com/v0/topstories.json
  https://hacker-news.firebaseio.com/v0/item/{id}.json

Kita ambil top stories, filter yang mengandung kata kunci pain point
(mis. "pain", "frustrating", "wish there was", "why is it so hard").
"""
import asyncio
from datetime import datetime, timezone

import httpx

from app.models.pain_point import PainPoint

BASE = "https://hacker-news.firebaseio.com/v0"
PAIN_KEYWORDS = [
    "pain", "frustrat", "annoying", "wish there was", "why is it so hard",
    "struggle", "hate", "broken", "terrible", "worst", "nightmare",
    "somebody make", "please build", "need a tool",
]


async def _fetch_json(client: httpx.AsyncClient, url: str) -> dict:
    r = await client.get(url, timeout=15.0)
    r.raise_for_status()
    return r.json()


async def scrape_hackernews(
    max_stories: int = 50,
    keywords: list[str] | None = None,
) -> list[PainPoint]:
    """Ambil top stories HN, filter yang relevan dengan pain point."""
    kw = keywords or PAIN_KEYWORDS
    async with httpx.AsyncClient(timeout=20.0) as client:
        ids = await _fetch_json(client, f"{BASE}/topstories.json")
        ids = ids[:max_stories]
        items = await asyncio.gather(
            *[_fetch_json(client, f"{BASE}/item/{i}.json") for i in ids],
            return_exceptions=True,
        )

    points: list[PainPoint] = []
    for item in items:
        if isinstance(item, Exception) or not isinstance(item, dict):
            continue
        title = item.get("title", "") or ""
        text = item.get("text", "") or ""
        combined = f"{title}\n{text}".lower()
        if not any(k.lower() in combined for k in kw):
            continue
        points.append(
            PainPoint(
                source="hackernews",
                source_id=str(item.get("id", "")),
                subreddit=None,
                title=title,
                body=text,
                url=f"https://news.ycombinator.com/item?id={item.get('id')}",
                score=int(item.get("score", 0) or 0),
                num_comments=len(item.get("kids", []) or []),
                created_utc=datetime.fromtimestamp(
                    float(item.get("time", 0)), tz=timezone.utc
                ),
                author=item.get("by"),
            )
        )

    print(f"[hn] {len(points)} pain point dari {len(ids)} top stories")
    return points

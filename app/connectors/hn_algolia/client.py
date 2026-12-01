import os
import asyncio
import httpx
from typing import Optional, List
from dataclasses import dataclass

@dataclass
class HNConfig:
    api_base: str = os.getenv("HN_ALGOLIA_API_BASE", "https://hn.algolia.com/api/v1")
    tags: str = os.getenv("HN_ALGOLIA_TAGS", "story,comment")
    page_size: int = int(os.getenv("HN_ALGOLIA_PAGE_SIZE", "1000"))
    max_pages: int = int(os.getenv("HN_ALGOLIA_MAX_PAGES", "10"))

class HNClient:
    def __init__(self, config: Optional[HNConfig] = None):
        self.config = config or HNConfig()
        self.client = httpx.AsyncClient(timeout=30.0)
        self.tokens = 100
        self.last_refill = asyncio.get_event_loop().time()
    
    async def close(self):
        await self.client.aclose()
    
    async def _rate_limit(self):
        now = asyncio.get_event_loop().time()
        elapsed = now - self.last_refill
        self.tokens = min(100, self.tokens + int(elapsed * 10))
        self.last_refill = now
        
        if self.tokens <= 0:
            import logging
            logging.warning("HN rate limit bucket empty, waiting")
            await asyncio.sleep(1)
            self.tokens = 10
        
        self.tokens -= 1
    
    async def fetch_hits(self, since_ts: int, tags: Optional[str] = None, page: int = 0) -> List[dict]:
        await self._rate_limit()
        
        params = {
            "tags": tags or self.config.tags,
            "numericFilters": f"created_at_i>{since_ts}",
            "hitsPerPage": self.config.page_size,
            "page": page
        }
        
        url = f"{self.config.api_base}/search_by_date"
        
        for attempt in range(3):
            try:
                response = await self.client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                return data.get("hits", [])
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise
            except Exception:
                if attempt == 2:
                    raise
                await asyncio.sleep(2 ** attempt)
        return []
    
    async def fetch_all(self, since: str, until: str, tags: Optional[str] = None) -> List[dict]:
        from datetime import datetime
        since_ts = int(datetime.fromisoformat(since.replace('Z', '+00:00')).timestamp())
        until_ts = int(datetime.fromisoformat(until.replace('Z', '+00:00')).timestamp())
        
        all_hits = []
        for page in range(self.config.max_pages):
            hits = await self.fetch_hits(since_ts, tags, page)
            if not hits:
                break
            # Filter by until timestamp
            filtered = [h for h in hits if h.get("created_at_i", 0) <= until_ts]
            all_hits.extend(filtered)
            if len(hits) < self.config.page_size:
                break
            if len(filtered) < len(hits):
                break
        return all_hits
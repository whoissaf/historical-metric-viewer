import os
import asyncio
from typing import Optional, List, Dict
from dataclasses import dataclass

@dataclass
class GPPlayConfig:
    app_ids: List[str] = None
    lang: str = os.getenv("GPLAY_LANG", "en")
    country: str = os.getenv("GPLAY_COUNTRY", "us")
    count_per_app: int = int(os.getenv("GPLAY_COUNT_PER_APP", "200"))
    sleep_ms: int = int(os.getenv("GPLAY_SLEEP_MS", "1000"))
    
    def __post_init__(self):
        if self.app_ids is None:
            env_ids = os.getenv("GPLAY_APP_IDS", "")
            self.app_ids = [x.strip() for x in env_ids.split(",") if x.strip()]

class GPPlayClient:
    def __init__(self, config: Optional[GPPlayConfig] = None):
        self.config = config or GPPlayConfig()
    
    async def fetch_reviews(self, app_id: str, count: int) -> List[dict]:
        try:
            from google_play_scraper import reviews, Sort
        except ImportError:
            raise RuntimeError("google-play-scraper not installed")
        
        all_reviews = []
        continuation_token = None
        
        while len(all_reviews) < count:
            try:
                result, continuation_token = reviews(
                    app_id,
                    lang=self.config.lang,
                    country=self.config.country,
                    sort=Sort.NEWEST,
                    count=min(200, count - len(all_reviews)),
                    filter_score_with=None,
                    continuation_token=continuation_token
                )
                all_reviews.extend(result)
                if not continuation_token:
                    break
                await asyncio.sleep(self.config.sleep_ms / 1000)
            except Exception as e:
                if "429" in str(e):
                    await asyncio.sleep(2)
                    continue
                raise
        
        return all_reviews[:count]
    
    async def fetch_all(self, app_ids: List[str], count_per_app: int) -> List[dict]:
        all_results = []
        for app_id in app_ids:
            try:
                reviews = await self.fetch_reviews(app_id, count_per_app)
                for r in reviews:
                    r["app_id"] = app_id
                all_results.extend(reviews)
                await asyncio.sleep(self.config.sleep_ms / 1000)
            except Exception as e:
                import logging
                logging.error(f"Failed to fetch reviews for {app_id}: {e}")
        return all_results
import os
import asyncio
import httpx
from typing import Optional
from dataclasses import dataclass

@dataclass
class CFPBConfig:
    api_base_url: str = os.getenv("CFPB_API_BASE_URL", "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/")
    request_timeout: int = int(os.getenv("CFPB_REQUEST_TIMEOUT", "30"))
    page_size: int = int(os.getenv("CFPB_PAGE_SIZE", "1000"))
    max_retries: int = int(os.getenv("CFPB_MAX_RETRIES", "3"))

class CFPBClient:
    def __init__(self, config: Optional[CFPBConfig] = None):
        self.config = config or CFPBConfig()
        self.client = httpx.AsyncClient(timeout=self.config.request_timeout)
    
    async def close(self):
        await self.client.aclose()
    
    async def fetch_complaints(self, since: str, until: str, page: int = 0):
        params = {
            "date_received_min": since,
            "date_received_max": until,
            "size": self.config.page_size,
            "sort": "created_date_desc",
            "page": page
        }
        
        for attempt in range(self.config.max_retries):
            try:
                response = await self.client.get(self.config.api_base_url, params=params)
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    if retry_after:
                        wait_time = int(retry_after)
                    else:
                        wait_time = 2 ** attempt
                    import logging
                    logging.warning(f"Rate limited, waiting {wait_time}s (attempt {attempt + 1}/{self.config.max_retries})")
                    await asyncio.sleep(wait_time)
                    continue
                
                response.raise_for_status()
                return response.json()
            except httpx.TimeoutException:
                import logging
                logging.warning(f"Timeout fetching CFPB complaints (attempt {attempt + 1}/{self.config.max_retries})")
                if attempt == self.config.max_retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 500:
                    import logging
                    logging.warning(f"Server error {e.response.status_code} (attempt {attempt + 1}/{self.config.max_retries})")
                    if attempt == self.config.max_retries - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)
                else:
                    raise
        return None
    
    async def fetch_all(self, since: str, until: str):
        all_results = []
        page = 0
        while True:
            data = await self.fetch_complaints(since, until, page)
            if not data or "hits" not in data or not data["hits"]["hits"]:
                break
            all_results.extend(data["hits"]["hits"])
            if len(data["hits"]["hits"]) < self.config.page_size:
                break
            page += 1
        return all_results
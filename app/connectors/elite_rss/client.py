import os
import json
import asyncio
import aiohttp
import feedparser
from typing import Optional, List, Dict
from dataclasses import dataclass
from datetime import datetime, timezone

FEEDS = [
    {"url": "https://news.ycombinator.com/rss", "segment": "elite", "domain": "technology", "subdomain": "hacker_news"},
    {"url": "https://www.theverge.com/rss/index.xml", "segment": "elite", "domain": "technology", "subdomain": "consumer_tech"},
    {"url": "https://techcrunch.com/feed/", "segment": "elite", "domain": "technology", "subdomain": "startups"},
    {"url": "https://stratechery.com/feed/", "segment": "elite", "domain": "technology", "subdomain": "strategy"},
    {"url": "https://www.ben-evans.com/feed", "segment": "elite", "domain": "technology", "subdomain": "analysis"},
]

@dataclass
class RSSConfig:
    feeds: List[Dict] = None
    timeout: int = int(os.getenv("ELITE_RSS_TIMEOUT", "30"))
    max_entries_per_feed: int = int(os.getenv("ELITE_RSS_MAX_ENTRIES_PER_FEED", "100"))
    user_agent: str = os.getenv("ELITE_RSS_USER_AGENT", "GCIS-EliteRSS/1.0")
    
    def __post_init__(self):
        if self.feeds is None:
            env_feeds = os.getenv("ELITE_RSS_FEEDS_JSON")
            if env_feeds:
                self.feeds = json.loads(env_feeds)
            else:
                self.feeds = FEEDS

class RSSClient:
    def __init__(self, config: Optional[RSSConfig] = None):
        self.config = config or RSSConfig()
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.config.timeout),
            headers={"User-Agent": self.config.user_agent}
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def fetch_feed(self, feed_config: Dict, since: datetime, until: datetime) -> List[Dict]:
        url = feed_config["url"]
        try:
            async with self.session.get(url) as resp:
                if resp.status >= 500:
                    raise Exception(f"Feed {url} returned {resp.status}")
                content = await resp.text()
        except asyncio.TimeoutError:
            raise Exception(f"Feed {url} timed out")
        except Exception as e:
            raise Exception(f"Feed {url} error: {e}")
        
        parsed = feedparser.parse(content)
        entries = []
        
        for entry in parsed.entries[:self.config.max_entries_per_feed]:
            published = None
            for date_field in ["published_parsed", "updated_parsed"]:
                if entry.get(date_field):
                    published = datetime(*entry[date_field][:6], tzinfo=timezone.utc)
                    break
            
            if not published:
                published = datetime.now(timezone.utc)
            
            if published < since or published > until:
                continue
            
            entry["_feed_config"] = feed_config
            entry["_published_dt"] = published
            entries.append(entry)
        
        return entries
    
    async def fetch_all(self, since: str, until: str) -> List[Dict]:
        since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
        until_dt = datetime.fromisoformat(until.replace('Z', '+00:00'))
        
        all_entries = []
        for feed_config in self.config.feeds:
            try:
                entries = await self.fetch_feed(feed_config, since_dt, until_dt)
                all_entries.extend(entries)
            except Exception as e:
                import logging
                logging.error(f"Failed to fetch feed {feed_config['url']}: {e}")
        
        return all_entries
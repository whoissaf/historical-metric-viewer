from app.schemas.pain_point import PainPoint
from app.core.normalize import compute_dedup_hash
from typing import Dict
import re

def strip_html(text: str) -> str:
    return re.sub(r'<[^<]+?>', '', text or '')

def map_entry(entry: Dict, feed_config: Dict) -> PainPoint:
    link = entry.get("link") or entry.get("id") or entry.get("guid", "")
    title = entry.get("title", "Untitled")
    summary = entry.get("summary") or entry.get("description") or ""
    
    # Try content[0].value if summary is empty
    if not summary and entry.get("content"):
        summary = entry["content"][0].get("value", "")
    
    body = strip_html(summary)
    
    segment = feed_config.get("segment", "elite")
    domain = feed_config.get("domain", "technology")
    subdomain = feed_config.get("subdomain", "general")
    
    dedup_hash = compute_dedup_hash(f"{link}:{title}:{body}")
    
    metadata = {
        "subdomain": subdomain,
        "author": entry.get("author"),
        "published": entry.get("published"),
        "feed_url": feed_config.get("url"),
    }
    
    return PainPoint(
        source_id=link,
        source="elite_rss",
        segment=segment,
        domain=domain,
        subdomain=subdomain,
        title=title,
        body=body,
        dedup_hash=dedup_hash,
        metadata=metadata
    )
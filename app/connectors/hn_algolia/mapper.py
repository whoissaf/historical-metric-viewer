from app.schemas.pain_point import PainPoint
from app.core.normalize import compute_dedup_hash
import re

DOMAIN_KEYWORDS = {
    "frontend": ["react", "vue", "css", "html", "javascript", "typescript", "frontend"],
    "backend": ["api", "database", "sql", "redis", "kafka", "microservice", "backend"],
    "devops": ["docker", "kubernetes", "aws", "gcp", "terraform", "ci/cd", "deployment"],
    "ai_ml": ["llm", "gpt", "transformer", "training", "inference", "model"],
}

def determine_subdomain(title: str, body: str) -> str:
    text = (title + " " + body).lower()
    for subdomain, keywords in DOMAIN_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return subdomain
    return "general"

def map_hit(hit: dict) -> PainPoint:
    object_id = hit.get("objectID", "")
    
    title = hit.get("title") or hit.get("story_title") or f"HN Comment {object_id}"
    body = hit.get("story_text") or hit.get("comment_text") or hit.get("text") or ""
    
    subdomain = determine_subdomain(title, body)
    
    dedup_hash = compute_dedup_hash(f"{object_id}:{title}:{body}")
    
    return PainPoint(
        source_id=str(object_id),
        source="hn_algolia",
        segment="middle",
        domain="technology",
        subdomain=subdomain,
        title=title,
        body=body,
        dedup_hash=dedup_hash,
        metadata={
            "subdomain": subdomain,
            "author": hit.get("author"),
            "url": hit.get("url"),
            "points": hit.get("points"),
            "num_comments": hit.get("num_comments"),
            "story_id": hit.get("story_id"),
            "parent_id": hit.get("parent_id"),
            "created_at_i": hit.get("created_at_i"),
            "type": hit.get("_tags", [""])[0] if hit.get("_tags") else "",
        }
    )
from sqlalchemy import or_
"""PRD Generator Service (Ticket 08).

This service synthesizes structured PRDs from pain point clusters.
Logic extracted from baseline app/api/v1/prd.py and refactored for testability.
"""
import hashlib
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from jinja2 import Environment, FileSystemLoader, TemplateNotFound
from sqlalchemy import select, String
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CrossSegmentPattern, PainPointDB
from app.llm import LLMWrapper
from app.schemas.prd import (
    PRDGenerateRequest,
    PRDGenerationError,
    PRDResponse,
)

# Load Jinja2 templates from app/prompts/
TEMPLATE_DIR = Path(__file__).parent.parent.parent / "prompts"
jinja_env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))


class PRDCache:
    """Simple in-memory cache with 1-hour TTL.

    Note: For production, consider Redis or persistent cache
    (prd_cache table mentioned in ticket 08 spec).
    """

    def __init__(self):
        self._cache: Dict[str, Tuple[dict, float]] = {}

    def get(self, key: str) -> Optional[dict]:
        if key in self._cache:
            value, timestamp = self._cache[key]
            if time.time() - timestamp < 3600:  # 1 hour TTL
                return value
            else:
                del self._cache[key]
        return None

    def set(self, key: str, value: dict) -> None:
        self._cache[key] = (value, time.time())


# Module-level cache instance
_prd_cache = PRDCache()


async def generate_prd(
    request: PRDGenerateRequest,
    session: AsyncSession,
) -> Tuple[PRDResponse, bool]:
    """Generate a PRD from pain point data.

    Args:
        request: PRD generation request (theme, segments, window, etc.).
        session: Async database session.

    Returns:
        Tuple of (PRDResponse, cache_hit: bool).

    Raises:
        PRDGenerationError: If validation fails, no data, LLM fails, or parse fails.
    """
    # Step 1: Validate theme exists in segments within time window
    cutoff = datetime.now(timezone.utc) - timedelta(days=request.time_window_days)

    stmt = select(PainPointDB).where(
        PainPointDB.llm_status == "completed",
        or_(PainPointDB.category.ilike(f"%{request.theme}%"), PainPointDB.themes.cast(String).like(f"%\"{request.theme}\"%")),
        PainPointDB.segment.in_(request.segments),
        PainPointDB.created_at >= cutoff,
    )

    result = await session.execute(stmt)
    pain_points = result.scalars().all()

    if not pain_points:
        raise PRDGenerationError(
            f"No pain points found for theme '{request.theme}' "
            f"in segments {request.segments}, last {request.time_window_days} days"
        )

    # Step 2: Check cache
    cache_key = _compute_cache_key(request)
    cached = _prd_cache.get(cache_key)
    if cached:
        return PRDResponse(**cached), True  # Cache hit

    # Step 3: Get cross-segment patterns
    stmt_patterns = select(CrossSegmentPattern).where(
        CrossSegmentPattern.themes.contains([request.theme])
    ).limit(10)

    result_patterns = await session.execute(stmt_patterns)
    patterns = result_patterns.scalars().all()

    # Step 4: Calculate theme stats
    total_count = len(pain_points)
    avg_sentiment = (
        sum(float(p.sentiment_score or 0) for p in pain_points) / total_count
        if total_count > 0
        else 0
    )

    # Step 5: Get top domains
    domain_counts: Dict[str, int] = {}
    for pp in pain_points:
        domain_counts[pp.domain] = domain_counts.get(pp.domain, 0) + 1
    top_domains = sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    # Step 6: Extract competitors via NER (simplified)
    competitor_mentions: List[str] = []
    if request.include_competitors:
        try:
            import spacy

            nlp = spacy.load("en_core_web_sm")
            for pp in pain_points[:50]:  # Limit for performance
                doc = nlp(pp.body)
                for ent in doc.ents:
                    if ent.label_ == "ORG":
                        competitor_mentions.append(ent.text)
            competitor_mentions = list(set(competitor_mentions))[:10]
        except Exception:
            competitor_mentions = []

    # Step 7: Build context for prompt
    context = {
        "theme": request.theme,
        "pain_points": [
            {
                "title": p.title,
                "body": p.body[:500],
                "segment": p.segment,
                "domain": p.domain,
                "sentiment_score": p.sentiment_score,
                "themes": p.themes or [],
            }
            for p in pain_points[:20]
        ],
        "cross_segment_patterns": [
            {
                "themes": p.themes or [],
                "support": p.support,
                "confidence": p.confidence,
            }
            for p in patterns
        ],
        "theme_stats": {
            "count": total_count,
            "avg_sentiment": avg_sentiment,
            "top_domains": top_domains,
        },
        "competitor_mentions": competitor_mentions,
    }

    # Step 8: Render Jinja2 template
    try:
        template = jinja_env.get_template("prd.v1.j2")
        prompt = template.render(**context)
    except TemplateNotFound as e:
        raise PRDGenerationError(f"Jinja2 template not found: {e}") from e
    except Exception as e:
        raise PRDGenerationError(f"Jinja2 template rendering failed: {e}") from e

    # Step 9: Call LLM
    wrapper = LLMWrapper()
    try:
        response = await wrapper.acompletion(
            [
                {"role": "system", "content": "You are a product manager. Generate a CONCISE PRD in valid JSON format. CRITICAL RULES: 1) Keep descriptions under 100 words. 2) Limit feature_requirements to MAXIMUM 3 items. 3) Ensure all lists (pain_points, goals) are valid JSON arrays. 4) Do NOT truncate the output; close all JSON brackets properly."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=4000
        )
    except Exception as e:
        raise PRDGenerationError(f"LLM call failed: {e}") from e

    # Step 10: Parse LLM response as JSON
    try:
        # Handle potential markdown code blocks from LLM
        raw_text = response.text.strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:-3].strip()
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:-3].strip()
        prd_data = json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise PRDGenerationError(f"Failed to parse LLM response as JSON: {e}\nRaw: {raw_text[:200]}") from e

    # Step 11: Validate required fields
    required_fields = [
        "title", "executive_summary", "problem_statement", "user_personas",
        "feature_requirements", "success_metrics", "risks_and_mitigations", "appendix",
    ]
    for field in required_fields:
        if field not in prd_data:
            raise PRDGenerationError(f"Missing required field: {field}")

    # Step 12: Validate feature requirements
    if len(prd_data.get("feature_requirements", [])) < 3:
        raise PRDGenerationError("At least 3 feature requirements required")

    for fr in prd_data.get("feature_requirements", []):
        if not fr.get("id", "").startswith("FR-"):
            raise PRDGenerationError("Feature requirement ID must be FR-XXX format")
        if fr.get("priority") not in ["P0", "P1", "P2"]:
            raise PRDGenerationError("Priority must be P0, P1, or P2")
        if len(fr.get("acceptance_criteria", [])) < 2:
            raise PRDGenerationError("Each feature must have at least 2 acceptance criteria")

    # Step 13: Cache the result
    _prd_cache.set(cache_key, prd_data)

    # Step 14: Return validated response
    try:
        return PRDResponse(**prd_data), False  # Cache miss
    except Exception as e:
        raise PRDGenerationError(f"PRD validation failed: {e}") from e


def _compute_cache_key(request: PRDGenerateRequest) -> str:
    """Compute cache key from request parameters."""
    key_data = (
        f"{request.theme}:{','.join(sorted(request.segments))}:"
        f"{request.time_window_days}:{request.format}"
    )
    return hashlib.sha256(key_data.encode()).hexdigest()

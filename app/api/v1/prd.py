from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
import hashlib
import json
import time

from app.db.session import get_session
from app.db.models import PainPointDB, CrossSegmentPattern
from app.llm import LLMWrapper
from app.core.config import settings

router = APIRouter(prefix="/api/v1", tags=["prd"])

class PRDGenerateRequest(BaseModel):
    theme: str
    segments: List[str]
    time_window_days: int = 90
    include_competitors: bool = True
    format: str = "markdown"

class FeatureRequirement(BaseModel):
    id: str
    title: str
    description: str
    priority: str
    user_story: str
    acceptance_criteria: List[str]

class UserPersona(BaseModel):
    name: str
    segment: str
    pain_points: List[str]
    goals: List[str]

class SuccessMetric(BaseModel):
    metric: str
    target: str
    rationale: str

class RiskMitigation(BaseModel):
    risk: str
    likelihood: str
    impact: str
    mitigation: str

class PRDResponse(BaseModel):
    title: str
    executive_summary: str
    problem_statement: str
    user_personas: List[UserPersona]
    feature_requirements: List[FeatureRequirement]
    success_metrics: List[SuccessMetric]
    risks_and_mitigations: List[RiskMitigation]
    appendix: str

class PRDCache:
    """Simple in-memory cache with TTL"""
    def __init__(self):
        self._cache = {}
    
    def get(self, key: str) -> Optional[dict]:
        if key in self._cache:
            value, timestamp = self._cache[key]
            if time.time() - timestamp < 3600:  # 1 hour TTL
                return value
            else:
                del self._cache[key]
        return None
    
    def set(self, key: str, value: dict):
        self._cache[key] = (value, time.time())

prd_cache = PRDCache()

@router.post("/prd/generate", response_model=PRDResponse)
async def generate_prd(
    request: PRDGenerateRequest,
    session: AsyncSession = Depends(get_session)
):
    # Validate theme exists in segments within time window
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(days=request.time_window_days)
    
    stmt = select(PainPointDB).where(
        PainPointDB.llm_status == "completed",
        PainPointDB.themes.contains([request.theme]),
        PainPointDB.segment.in_(request.segments),
        PainPointDB.created_at >= cutoff
    )
    
    result = await session.execute(stmt)
    pain_points = result.scalars().all()
    
    if not pain_points:
        raise HTTPException(
            400,
            detail=f"No pain points found for theme '{request.theme}' in segments {request.segments}, last {request.time_window_days} days"
        )
    
    # Check cache
    cache_key = hashlib.sha256(
        f"{request.theme}:{','.join(sorted(request.segments))}:{request.time_window_days}:{request.format}".encode()
    ).hexdigest()
    
    cached = prd_cache.get(cache_key)
    if cached:
        from fastapi import Response
        response = Response(content=json.dumps(cached), media_type="application/json")
        response.headers["X-PRD-Cache"] = "HIT"
        return response
    
    # Get cross-segment patterns
    stmt_patterns = select(CrossSegmentPattern).where(
        CrossSegmentPattern.themes.contains([request.theme])
    ).limit(10)
    
    result_patterns = await session.execute(stmt_patterns)
    patterns = result_patterns.scalars().all()
    
    # Calculate theme stats
    total_count = len(pain_points)
    avg_sentiment = sum(p.sentiment_score or 0 for p in pain_points) / total_count if total_count > 0 else 0
    
    # Get top domains
    domain_counts = {}
    for pp in pain_points:
        domain_counts[pp.domain] = domain_counts.get(pp.domain, 0) + 1
    top_domains = sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # Extract competitors via NER (simplified)
    competitor_mentions = []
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
    
    # Build context for prompt
    context = {
        "pain_points": [
            {
                "title": p.title,
                "body": p.body[:500],
                "segment": p.segment,
                "domain": p.domain,
                "sentiment_score": p.sentiment_score,
                "themes": p.themes
            }
            for p in pain_points[:20]
        ],
        "cross_segment_patterns": [
            {
                "themes": p.themes,
                "support": p.support,
                "confidence": p.confidence
            }
            for p in patterns
        ],
        "theme_stats": {
            "count": total_count,
            "avg_sentiment": avg_sentiment,
            "top_domains": top_domains
        },
        "competitor_mentions": competitor_mentions
    }
    
    # Use LLM to generate PRD
    wrapper = LLMWrapper()
    
    prompt = f"""Generate a comprehensive Product Requirements Document (PRD) for the theme "{request.theme}" based on the following pain point data.

Context:
{json.dumps(context, indent=2)}

Return a JSON object with these exact fields:
- title: string
- executive_summary: string
- problem_statement: string
- user_personas: array of objects with name, segment, pain_points, goals
- feature_requirements: array of objects with id (FR-001 format), title, description, priority (P0/P1/P2), user_story, acceptance_criteria (array of 2+ strings)
- success_metrics: array of objects with metric, target, rationale
- risks_and_mitigations: array of objects with risk, likelihood, impact, mitigation
- appendix: string (raw data summary)"""
    
    response = await wrapper.acompletion([
        {"role": "system", "content": "You are a product manager. Generate a detailed PRD in valid JSON format."},
        {"role": "user", "content": prompt}
    ])
    
    import json
    try:
        prd_data = json.loads(response.text)
    except json.JSONDecodeError:
        raise HTTPException(500, detail="Failed to parse LLM response as JSON")
    
    # Validate required fields
    required = ["title", "executive_summary", "problem_statement", "user_personas", 
                "feature_requirements", "success_metrics", "risks_and_mitigations", "appendix"]
    for field in required:
        if field not in prd_data:
            raise HTTPException(500, detail=f"Missing required field: {field}")
    
    if len(prd_data.get("feature_requirements", [])) < 3:
        raise HTTPException(500, detail="At least 3 feature requirements required")
    
    for fr in prd_data.get("feature_requirements", []):
        if not fr.get("id", "").startswith("FR-"):
            raise HTTPException(500, detail="Feature requirement ID must be FR-XXX format")
        if fr.get("priority") not in ["P0", "P1", "P2"]:
            raise HTTPException(500, detail="Priority must be P0, P1, or P2")
        if len(fr.get("acceptance_criteria", [])) < 2:
            raise HTTPException(500, detail="Each feature must have at least 2 acceptance criteria")
    
    # Cache the result
    prd_cache.set(cache_key, prd_data)
    
    from fastapi import Response
    resp = Response(content=json.dumps(prd_data), media_type="application/json")
    resp.headers["X-PRD-Cache"] = "MISS"
    return resp
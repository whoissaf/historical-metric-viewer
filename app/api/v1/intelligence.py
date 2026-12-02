from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.db.models import PainPointDB, CrossSegmentPattern
from app.core.security import verify_admin_key

router = APIRouter(prefix="/api/v1", tags=["intelligence"])

class PainPointSummary(BaseModel):
    id: str
    title: str
    sentiment_score: Optional[float]

class InsightResponse(BaseModel):
    theme: str
    segment_a_count: int
    segment_b_count: int
    overlap_score: float
    top_pain_points_a: List[PainPointSummary]
    top_pain_points_b: List[PainPointSummary]

class InsightsResponse(BaseModel):
    insights: List[InsightResponse]

@router.get("/intelligence/insights", response_model=InsightsResponse)
async def get_cross_segment_insights(
    segment_a: str = Query(..., description="First segment (e.g., bottom)"),
    segment_b: str = Query(..., description="Second segment (e.g., elite)"),
    min_overlap: int = Query(3, description="Minimum overlap count"),
    session: AsyncSession = Depends(get_session)
):
    # Get themes for segment_a
    stmt_a = select(PainPointDB.themes, func.count(PainPointDB.id)).where(
        PainPointDB.segment == segment_a,
        PainPointDB.llm_status == "completed"
    ).group_by(PainPointDB.themes)
    
    result_a = await session.execute(stmt_a)
    themes_a = {}
    for row in result_a:
        if not row[0]:
            continue
        for t in row[0]:
            themes_a[t] = themes_a.get(t, 0) + row[1]
    
    # Get themes for segment_b
    stmt_b = select(PainPointDB.themes, func.count(PainPointDB.id)).where(
        PainPointDB.segment == segment_b,
        PainPointDB.llm_status == "completed"
    ).group_by(PainPointDB.themes)
    
    result_b = await session.execute(stmt_b)
    themes_b = {}
    for row in result_b:
        if not row[0]:
            continue
        for t in row[0]:
            themes_b[t] = themes_b.get(t, 0) + row[1]
    
    # Find overlapping themes
    all_themes = set(themes_a.keys()) | set(themes_b.keys())
    insights = []
    
    for theme in all_themes:
        count_a = themes_a.get(theme, 0)
        count_b = themes_b.get(theme, 0)
        
        if count_a < min_overlap or count_b < min_overlap:
            continue
        
        overlap_score = 2 * min(count_a, count_b) / (count_a + count_b)
        
        # Get top pain points for segment_a with this theme
        stmt_pp_a = select(PainPointDB).where(
            PainPointDB.segment == segment_a,
            PainPointDB.themes.contains([theme]),
            PainPointDB.llm_status == "completed"
        ).order_by(PainPointDB.created_at.desc()).limit(3)
        
        result_pp_a = await session.execute(stmt_pp_a)
        pp_a = result_pp_a.scalars().all()
        
        # Get top pain points for segment_b with this theme
        stmt_pp_b = select(PainPointDB).where(
            PainPointDB.segment == segment_b,
            PainPointDB.themes.contains([theme]),
            PainPointDB.llm_status == "completed"
        ).order_by(PainPointDB.created_at.desc()).limit(3)
        
        result_pp_b = await session.execute(stmt_pp_b)
        pp_b = result_pp_b.scalars().all()
        
        insights.append(InsightResponse(
            theme=theme,
            segment_a_count=count_a,
            segment_b_count=count_b,
            overlap_score=overlap_score,
            top_pain_points_a=[
                PainPointSummary(id=str(p.id), title=p.title, sentiment_score=p.sentiment_score)
                for p in pp_a
            ],
            top_pain_points_b=[
                PainPointSummary(id=str(p.id), title=p.title, sentiment_score=p.sentiment_score)
                for p in pp_b
            ]
        ))
    
    return InsightsResponse(insights=insights)

class PatternDetectionRequest(BaseModel):
    min_support: int = 5
    min_confidence: float = 0.6
    time_window_days: int = 30

class PatternDetectionResponse(BaseModel):
    patterns_found: int
    pattern_ids: List[str]

@router.post("/admin/intelligence/detect-patterns", response_model=PatternDetectionResponse)
async def detect_patterns(
    request: PatternDetectionRequest,
    admin_key: str = Depends(verify_admin_key),
    session: AsyncSession = Depends(get_session)
):
    from datetime import datetime, timedelta
    
    cutoff = datetime.utcnow() - timedelta(days=request.time_window_days)
    
    # Simple pattern detection - find theme combinations that appear together
    stmt = select(PainPointDB).where(
        PainPointDB.llm_status == "completed",
        PainPointDB.created_at >= cutoff
    )
    
    result = await session.execute(stmt)
    pain_points = result.scalars().all()
    
    # Count theme co-occurrences
    from collections import Counter, defaultdict
    theme_pairs = Counter()
    theme_counts = Counter()
    
    for pp in pain_points:
        themes = pp.themes or []
        for theme in themes:
            theme_counts[theme] += 1
        for i, t1 in enumerate(themes):
            for t2 in themes[i+1:]:
                pair = tuple(sorted([t1, t2]))
                theme_pairs[pair] += 1
    
    patterns_found = 0
    pattern_ids = []
    
    for (t1, t2), support in theme_pairs.items():
        if support < request.min_support:
            continue
        
        # Calculate confidence and lift
        count_t1 = theme_counts[t1]
        count_t2 = theme_counts[t2]
        total = len(pain_points)
        
        confidence = support / min(count_t1, count_t2) if min(count_t1, count_t2) > 0 else 0
        lift = (support / total) / ((count_t1 / total) * (count_t2 / total)) if count_t1 > 0 and count_t2 > 0 else 0
        
        if confidence >= request.min_confidence:
            pattern = CrossSegmentPattern(
                pattern_type="theme_cooccurrence",
                segments=["bottom", "middle", "elite"],  # Simplified
                themes=[t1, t2],
                support=support,
                confidence=confidence,
                lift=lift
            )
            session.add(pattern)
            await session.flush()
            pattern_ids.append(str(pattern.id))
            patterns_found += 1
    
    await session.commit()
    return PatternDetectionResponse(patterns_found=patterns_found, pattern_ids=pattern_ids)

class ThemeAutocompleteResponse(BaseModel):
    themes: List[str]

@router.get("/themes/autocomplete", response_model=ThemeAutocompleteResponse)
async def autocomplete_themes(
    q: str = Query("", description="Prefix to match"),
    limit: int = Query(10, description="Maximum results"),
    session: AsyncSession = Depends(get_session)
):
    stmt = select(PainPointDB.themes).where(
        PainPointDB.llm_status == "completed"
    )
    
    result = await session.execute(stmt)
    all_themes = []
    for row in result:
        if row[0]:
            all_themes.extend(row[0])
    
    from collections import Counter
    theme_counts = Counter(all_themes)
    
    if q:
        filtered = [(t, c) for t, c in theme_counts.items() if t.lower().startswith(q.lower())]
    else:
        filtered = list(theme_counts.items())
    
    filtered.sort(key=lambda x: x[1], reverse=True)
    themes = [t for t, c in filtered[:limit]]
    
    return ThemeAutocompleteResponse(themes=themes)
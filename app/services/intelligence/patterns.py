from datetime import datetime, timezone, timedelta
from collections import Counter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import PainPointDB, CrossSegmentPattern
from app.schemas.intelligence import PatternDetectionRequest, PatternDetectionResponse

async def detect_cross_segment_patterns(session: AsyncSession, request: PatternDetectionRequest) -> PatternDetectionResponse:
    cutoff = datetime.now(timezone.utc) - timedelta(days=request.time_window_days)
    
    # Simple pattern detection - find theme combinations that appear together
    stmt = select(PainPointDB).where(
        PainPointDB.llm_status == "completed",
        PainPointDB.created_at >= cutoff
    )
    
    result = await session.execute(stmt)
    pain_points = result.scalars().all()
    
    # Count theme co-occurrences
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
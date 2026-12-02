from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.core.security import verify_admin_key
from app.schemas.intelligence import (
    InsightsResponse,
    PatternDetectionRequest,
    PatternDetectionResponse,
    ThemeAutocompleteResponse,
)
from app.services.intelligence import (
    generate_cross_segment_insights,
    detect_cross_segment_patterns,
    autocomplete_themes,
)

router = APIRouter(prefix="/api/v1", tags=["intelligence"])

@router.get("/intelligence/insights", response_model=InsightsResponse)
async def get_cross_segment_insights(
    segment_a: str = Query(..., description="First segment (e.g., bottom)"),
    segment_b: str = Query(..., description="Second segment (e.g., elite)"),
    min_overlap: int = Query(3, description="Minimum overlap count"),
    session: AsyncSession = Depends(get_session),
):
    return await generate_cross_segment_insights(session, segment_a, segment_b, min_overlap)

@router.post("/admin/intelligence/detect-patterns", response_model=PatternDetectionResponse)
async def detect_patterns(
    request: PatternDetectionRequest,
    admin_key: str = Depends(verify_admin_key),
    session: AsyncSession = Depends(get_session),
):
    return await detect_cross_segment_patterns(session, request)

@router.get("/themes/autocomplete", response_model=ThemeAutocompleteResponse)
async def autocomplete_themes_endpoint(
    q: str = Query("", description="Prefix to match"),
    limit: int = Query(10, description="Maximum results"),
    session: AsyncSession = Depends(get_session),
):
    return await autocomplete_themes(session, q, limit)

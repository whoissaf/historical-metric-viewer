"""PRD Generator API Endpoint (Ticket 08).

This is a thin wrapper that calls the service layer (app/services/prd/generator.py).
All logic moved to service for testability and separation of concerns.
"""
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.schemas.prd import PRDGenerateRequest, PRDGenerationError, PRDResponse
from app.services.prd.generator import generate_prd

router = APIRouter(prefix="/api/v1", tags=["prd"])


@router.post("/prd/generate", response_model=PRDResponse)
async def prd_generate(
    request: PRDGenerateRequest,
    session: AsyncSession = Depends(get_session),
):
    """Generate a PRD from pain point data.

    - Validates theme exists in segments within time window
    - Calls LLM to synthesize PRD
    - Caches result for 1 hour (X-PRD-Cache header: HIT/MISS)
    """
    try:
        prd_response, cache_hit = await generate_prd(request, session)
    except PRDGenerationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {e}")

    # Add cache hit/miss header
    response = Response(content=prd_response.model_dump_json(), media_type="application/json")
    response.headers["X-PRD-Cache"] = "HIT" if cache_hit else "MISS"
    return response

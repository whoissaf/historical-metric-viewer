from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List
from uuid import UUID
import uuid as uuid_lib

from app.db.session import get_session
from app.db.models import PainPointDB, LLMProcessingJob
from app.core.security import verify_admin_key
from sqlalchemy import select

router = APIRouter(prefix="/api/v1/admin/llm", tags=["admin-llm"])

class ProcessRequest(BaseModel):
    pain_point_ids: List[UUID]
    stages: List[str]  # "classify", "theme"

class ProcessResponse(BaseModel):
    job_ids: List[UUID]
    status: str = "queued"

@router.post("/process", response_model=ProcessResponse)
async def process_pain_points(
    request: ProcessRequest,
    admin_key: str = Depends(verify_admin_key),
    session = Depends(get_session)
):
    # Validate stages
    valid_stages = {"classify", "theme"}
    for stage in request.stages:
        if stage not in valid_stages:
            raise HTTPException(400, f"Invalid stage: {stage}. Valid: {valid_stages}")
    
    # Create batch_id
    batch_id = uuid_lib.uuid4()
    job_ids = []
    
    for pain_point_id in request.pain_point_ids:
        # Verify pain point exists
        stmt = select(PainPointDB).where(PainPointDB.id == pain_point_id)
        result = await session.execute(stmt)
        pp = result.scalar_one_or_none()
        
        if not pp:
            raise HTTPException(404, f"Pain point {pain_point_id} not found")
        
        for stage in request.stages:
            job = LLMProcessingJob(
                pain_point_id=pain_point_id,
                stage=stage,
                prompt_version=f"{stage}.v1",
                input_hash="",  # Will be filled by worker
                status="queued",
                batch_id=batch_id
            )
            session.add(job)
            await session.flush()
            job_ids.append(job.id)
    
    await session.commit()
    return ProcessResponse(job_ids=job_ids, status="queued")
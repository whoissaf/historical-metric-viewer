import asyncio
import json
import hashlib
from sqlalchemy import select, update
from app.db.session import get_session
from app.db.models import PainPointDB, LLMProcessingJob
from app.tasks.classification import classify_pain_point
from app.tasks.theme_extraction import extract_themes

async def process_job(job: LLMProcessingJob, session):
    # Idempotency: skip if already completed
    if job.status == "completed":
        return
    
    # Get pain point
    stmt = select(PainPointDB).where(PainPointDB.id == job.pain_point_id)
    result = await session.execute(stmt)
    pp = result.scalar_one_or_none()
    
    if not pp:
        job.status = "failed"
        job.error = "Pain point not found"
        return
    
    # Compute input hash
    input_data = f"{pp.title}:{pp.body}"
    job.input_hash = hashlib.sha256(input_data.encode()).hexdigest()
    
    job.status = "running"
    await session.commit()
    
    try:
        if job.stage == "classify":
            result = await classify_pain_point(pp)
            job.output_json = {
                "sentiment_score": result.sentiment_score,
                "category": result.category,
                "urgency": result.urgency,
                "confidence": result.confidence
            }
            # Update pain point llm_status to processing
            pp.llm_status = "processing"
            pp.sentiment_score = result.sentiment_score
            pp.category = result.category
            pp.urgency = result.urgency
            pp.confidence = result.confidence
            
        elif job.stage == "theme":
            result = await extract_themes(pp)
            job.output_json = {
                "themes": result.themes,
                "primary_theme": result.primary_theme
            }
            # Update pain point llm_status to completed
            pp.llm_status = "completed"
            pp.themes = result.themes
            
        job.status = "completed"
        
    except ValueError as e:
        if str(e) == "out_of_range_sentiment":
            job.status = "failed"
            job.error = "out_of_range_sentiment"
            pp.llm_status = "failed"
        else:
            raise
    except Exception as e:
        job.status = "failed"
        job.error = str(e)
        pp.llm_status = "failed"
    
    await session.commit()

async def run_worker():
    while True:
        async for session in get_session():
            # Find queued jobs
            stmt = select(LLMProcessingJob).where(LLMProcessingJob.status == "queued").limit(10)
            result = await session.execute(stmt)
            jobs = result.scalars().all()
            
            for job in jobs:
                await process_job(job, session)
        
        await asyncio.sleep(5)  # Poll every 5 seconds

if __name__ == "__main__":
    asyncio.run(run_worker())
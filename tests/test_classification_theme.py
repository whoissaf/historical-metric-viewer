import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from uuid import uuid4, UUID
from app.tasks.classification import classify_pain_point, ClassificationResult
from app.tasks.theme_extraction import extract_themes, ThemeResult
from app.schemas.pain_point import PainPoint
from app.db.models import PainPointDB, LLMProcessingJob
from app.workers.llm_processor import process_job
from sqlalchemy import select, func

class MockPainPoint:
    def __init__(self, title="Test", body="Test body", id=None):
        self.title = title
        self.body = body
        self.id = id

@pytest.mark.asyncio
async def test_classify_pain_point_success():
    mock_pp = MockPainPoint(title="Billing issue", body="I was charged twice")
    
    mock_response = MagicMock()
    mock_response.text = '{"sentiment_score": 0.5, "category": "billing", "urgency": "high", "confidence": 0.9}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        result = await classify_pain_point(mock_pp)
        
        assert isinstance(result, ClassificationResult)
        assert result.sentiment_score == 0.5
        assert result.category == "billing"
        assert result.urgency == "high"
        assert result.confidence == 0.9

@pytest.mark.asyncio
async def test_classify_pain_point_out_of_range():
    mock_pp = MockPainPoint(title="Test", body="Test")
    
    mock_response = MagicMock()
    mock_response.text = '{"sentiment_score": 1.5, "category": "test", "urgency": "low", "confidence": 0.5}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        with pytest.raises(ValueError, match="out_of_range_sentiment"):
            await classify_pain_point(mock_pp)

@pytest.mark.asyncio
async def test_extract_themes_success():
    mock_pp = MockPainPoint(title="Pricing complaint", body="Too expensive")
    
    mock_response = MagicMock()
    mock_response.text = '{"themes": ["pricing", "value"], "primary_theme": "pricing"}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        result = await extract_themes(mock_pp)
        
        assert isinstance(result, ThemeResult)
        assert result.themes == ["pricing", "value"]
        assert result.primary_theme == "pricing"


# --- NEW DB INTEGRATION TESTS FOR ACs 1-6 ---

@pytest.mark.asyncio
async def test_admin_endpoint_creates_jobs(db):
    """AC #1: Admin endpoint creates classify jobs with prompt_version='classify.v1'."""
    from app.api.v1.admin.llm import process_pain_points
    from app.core.security import verify_admin_key
    from app.db.session import get_session
    from fastapi.testclient import TestClient
    from app.main import app
    
    # Create 2 PainPoint records in test DB
    async for session in get_session():
        pp1 = PainPointDB(
            source_id="test-1",
            source="test",
            segment="bottom",
            domain="finance",
            title="Billing issue",
            body="Charged twice",
            dedup_hash="hash1",
            llm_status="pending"
        )
        pp2 = PainPointDB(
            source_id="test-2",
            source="test",
            segment="bottom",
            domain="finance",
            title="Login issue",
            body="Cannot login",
            dedup_hash="hash2",
            llm_status="pending"
        )
        session.add_all([pp1, pp2])
        await session.commit()
        await session.refresh(pp1)
        await session.refresh(pp2)
        id1, id2 = pp1.id, pp2.id
    
    # POST /api/v1/admin/llm/process with X-Admin-Key header
    client = TestClient(app)
    response = client.post(
        "/api/v1/admin/llm/process",
        headers={"X-Admin-Key": "test_" + "x" * 32},
        json={"pain_point_ids": [str(id1), str(id2)], "stages": ["classify"]}
    )
    
    # Assert 200 response with 2 job_ids
    assert response.status_code == 200
    data = response.json()
    assert "job_ids" in data
    assert len(data["job_ids"]) == 2
    assert data["status"] == "queued"
    
    # Query DB: SELECT COUNT(*) FROM llm_processing_jobs WHERE stage='classify' == 2
    async for session in get_session():
        stmt = select(func.count()).select_from(LLMProcessingJob).where(LLMProcessingJob.stage == "classify")
        result = await session.execute(stmt)
        count = result.scalar()
        assert count == 2
        
        # Assert every job has prompt_version='classify.v1'
        stmt = select(LLMProcessingJob).where(LLMProcessingJob.stage == "classify")
        result = await session.execute(stmt)
        jobs = result.scalars().all()
        for job in jobs:
            assert job.prompt_version == "classify.v1"
            assert job.status == "queued"


@pytest.mark.asyncio
async def test_classification_updates_llm_status(db):
    """AC #2 DB-level: Classification updates llm_status to 'processing' (not 'classified')."""
    from app.db.session import get_session
    from app.tasks.classification import ClassificationResult
    
    # Create PainPoint with llm_status='pending' in DB
    async for session in get_session():
        pp = PainPointDB(
            source_id="test-classify",
            source="test",
            segment="bottom",
            domain="finance",
            title="Billing issue",
            body="Charged twice",
            dedup_hash="hash-classify",
            llm_status="pending"
        )
        session.add(pp)
        await session.commit()
        await session.refresh(pp)
        pp_id = pp.id
    
    # Create a classify job
    async for session in get_session():
        job = LLMProcessingJob(
            pain_point_id=pp_id,
            stage="classify",
            prompt_version="classify.v1",
            input_hash="",
            status="queued"
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        job_id = job.id
    
    # Mock LLM returns valid ClassificationResult
    mock_response = MagicMock()
    mock_response.text = '{"sentiment_score": 0.5, "category": "billing", "urgency": "high", "confidence": 0.9}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        # Run worker on classify job
        async for session in get_session():
            stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
            result = await session.execute(stmt)
            job = result.scalar_one()
            await process_job(job, session)
    
    # Assert job.status='completed'
    async for session in get_session():
        stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
        result = await session.execute(stmt)
        job = result.scalar_one()
        assert job.status == "completed"
        
        # Assert pain_point.llm_status='processing' (NOT 'classified')
        stmt = select(PainPointDB).where(PainPointDB.id == pp_id)
        result = await session.execute(stmt)
        pp = result.scalar_one()
        assert pp.llm_status == "processing"  # NOT 'classified'
        
        # Assert job.output_json contains sentiment_score, category, etc.
        assert job.output_json is not None
        assert "sentiment_score" in job.output_json
        assert "category" in job.output_json
        assert "urgency" in job.output_json
        assert "confidence" in job.output_json
        assert job.output_json["sentiment_score"] == 0.5
        assert job.output_json["category"] == "billing"


@pytest.mark.asyncio
async def test_theme_updates_llm_status(db):
    """AC #3 DB-level: Theme updates llm_status to 'completed' (not 'themed')."""
    from app.db.session import get_session
    from app.tasks.theme_extraction import ThemeResult
    
    # PainPoint llm_status='processing' (post-classify)
    async for session in get_session():
        pp = PainPointDB(
            source_id="test-theme",
            source="test",
            segment="bottom",
            domain="finance",
            title="Pricing complaint",
            body="Too expensive",
            dedup_hash="hash-theme",
            llm_status="processing"  # post-classify state
        )
        session.add(pp)
        await session.commit()
        await session.refresh(pp)
        pp_id = pp.id
    
    # Create a theme job
    async for session in get_session():
        job = LLMProcessingJob(
            pain_point_id=pp_id,
            stage="theme",
            prompt_version="theme.v1",
            input_hash="",
            status="queued"
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        job_id = job.id
    
    # Mock LLM returns valid ThemeResult
    mock_response = MagicMock()
    mock_response.text = '{"themes": ["pricing", "value"], "primary_theme": "pricing"}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        # Run worker on theme job
        async for session in get_session():
            stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
            result = await session.execute(stmt)
            job = result.scalar_one()
            await process_job(job, session)
    
    # Assert job.status='completed'
    async for session in get_session():
        stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
        result = await session.execute(stmt)
        job = result.scalar_one()
        assert job.status == "completed"
        
        # Assert pain_point.llm_status='completed' (NOT 'themed')
        stmt = select(PainPointDB).where(PainPointDB.id == pp_id)
        result = await session.execute(stmt)
        pp = result.scalar_one()
        assert pp.llm_status == "completed"  # NOT 'themed'
        
        # Assert themes saved
        assert pp.themes == ["pricing", "value"]


@pytest.mark.asyncio
async def test_out_of_range_full_pipeline(db):
    """AC #4 DB-level: Out-of-range sentiment fails job and sets llm_status='failed' (no clamping)."""
    from app.db.session import get_session
    
    # PainPoint llm_status='pending'
    async for session in get_session():
        pp = PainPointDB(
            source_id="test-oor",
            source="test",
            segment="bottom",
            domain="finance",
            title="Test",
            body="Test body",
            dedup_hash="hash-oor",
            llm_status="pending"
        )
        session.add(pp)
        await session.commit()
        await session.refresh(pp)
        pp_id = pp.id
    
    # Create a classify job
    async for session in get_session():
        job = LLMProcessingJob(
            pain_point_id=pp_id,
            stage="classify",
            prompt_version="classify.v1",
            input_hash="",
            status="queued"
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        job_id = job.id
    
    # Mock LLM returns sentiment_score=1.5 (out of range)
    mock_response = MagicMock()
    mock_response.text = '{"sentiment_score": 1.5, "category": "test", "urgency": "low", "confidence": 0.5}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        # Run worker
        async for session in get_session():
            stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
            result = await session.execute(stmt)
            job = result.scalar_one()
            await process_job(job, session)
    
    # Assert job.status='failed', job.error='out_of_range_sentiment'
    async for session in get_session():
        stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
        result = await session.execute(stmt)
        job = result.scalar_one()
        assert job.status == "failed"
        assert job.error == "out_of_range_sentiment"
        
        # Assert pain_point.llm_status='failed' (NOT 'processing', NOT clamped)
        stmt = select(PainPointDB).where(PainPointDB.id == pp_id)
        result = await session.execute(stmt)
        pp = result.scalar_one()
        assert pp.llm_status == "failed"


@pytest.mark.asyncio
async def test_batch_two_stages(db):
    """AC #5: Batch with two stages creates both classify and theme jobs, both complete."""
    from app.api.v1.admin.llm import process_pain_points
    from app.db.session import get_session
    from fastapi.testclient import TestClient
    from app.main import app
    from app.tasks.classification import ClassificationResult
    from app.tasks.theme_extraction import ThemeResult
    
    # Create 5 PainPoints
    async for session in get_session():
        pps = []
        for i in range(5):
            pp = PainPointDB(
                source_id=f"test-batch-{i}",
                source="test",
                segment="bottom",
                domain="finance",
                title=f"Issue {i}",
                body=f"Body {i}",
                dedup_hash=f"hash-batch-{i}",
                llm_status="pending"
            )
            pps.append(pp)
        session.add_all(pps)
        await session.commit()
        for pp in pps:
            await session.refresh(pp)
        ids = [pp.id for pp in pps]
    
    # POST admin endpoint with stages=["classify", "theme"]
    client = TestClient(app)
    response = client.post(
        "/api/v1/admin/llm/process",
        headers={"X-Admin-Key": "test_" + "x" * 32},
        json={"pain_point_ids": [str(id) for id in ids], "stages": ["classify", "theme"]}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert len(data["job_ids"]) == 10  # 5 * 2 stages
    
    # Mock LLM for classify
    classify_response = MagicMock()
    classify_response.text = '{"sentiment_score": 0.3, "category": "billing", "urgency": "medium", "confidence": 0.8}'
    
    # Mock LLM for theme
    theme_response = MagicMock()
    theme_response.text = '{"themes": ["pricing"], "primary_theme": "pricing"}'
    
    call_count = {"classify": 0, "theme": 0}
    
    async def mock_acompletion(messages):
        # Determine stage from system prompt
        system_content = messages[0]["content"] if messages else ""
        if "classifier" in system_content.lower():
            call_count["classify"] += 1
            return classify_response
        else:
            call_count["theme"] += 1
            return theme_response
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.side_effect = mock_acompletion
        mock_wrapper_class.return_value = mock_wrapper
        
        # Run worker to completion (process all queued jobs)
        async for session in get_session():
            # Process classify jobs first
            stmt = select(LLMProcessingJob).where(LLMProcessingJob.stage == "classify", LLMProcessingJob.status == "queued")
            result = await session.execute(stmt)
            jobs = result.scalars().all()
            for job in jobs:
                await process_job(job, session)
            
            # Then process theme jobs
            stmt = select(LLMProcessingJob).where(LLMProcessingJob.stage == "theme", LLMProcessingJob.status == "queued")
            result = await session.execute(stmt)
            jobs = result.scalars().all()
            for job in jobs:
                await process_job(job, session)
    
    # Query DB: SELECT stage, COUNT(*) GROUP BY stage
    async for session in get_session():
        stmt = select(LLMProcessingJob.stage, func.count()).where(LLMProcessingJob.status == "completed").group_by(LLMProcessingJob.stage)
        result = await session.execute(stmt)
        counts = dict(result.all())
        
        # Assert classify=5 AND theme=5 (both present, both complete)
        assert counts.get("classify", 0) == 5
        assert counts.get("theme", 0) == 5
        
        # Also verify all pain_points have llm_status='completed'
        stmt = select(PainPointDB).where(PainPointDB.id.in_(ids))
        result = await session.execute(stmt)
        pps = result.scalars().all()
        for pp in pps:
            assert pp.llm_status == "completed"


@pytest.mark.asyncio
async def test_worker_idempotency(db):
    """AC #6: Worker is idempotent - re-running completed job makes no new LLM call."""
    from app.db.session import get_session
    from app.tasks.classification import ClassificationResult
    
    # Create PainPoint
    async for session in get_session():
        pp = PainPointDB(
            source_id="test-idempotent",
            source="test",
            segment="bottom",
            domain="finance",
            title="Test",
            body="Test",
            dedup_hash="hash-idempotent",
            llm_status="pending"
        )
        session.add(pp)
        await session.commit()
        await session.refresh(pp)
        pp_id = pp.id
    
    # Create a completed job
    async for session in get_session():
        job = LLMProcessingJob(
            pain_point_id=pp_id,
            stage="classify",
            prompt_version="classify.v1",
            input_hash="test-hash",
            output_json={"sentiment_score": 0.5, "category": "test", "urgency": "low", "confidence": 0.5},
            status="completed"
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)
        job_id = job.id
    
    # Call worker.run_job(job_id) again with mock
    mock_response = MagicMock()
    mock_response.text = '{"sentiment_score": 0.5, "category": "test", "urgency": "low", "confidence": 0.5}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        # Run process_job again on completed job
        async for session in get_session():
            stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
            result = await session.execute(stmt)
            job = result.scalar_one()
            await process_job(job, session)
        
        # Assert no new LLM call made (mock assert_not_called)
        mock_wrapper.acompletion.assert_not_called()
    
    # Assert job still completed, no duplicate rows
    async for session in get_session():
        stmt = select(LLMProcessingJob).where(LLMProcessingJob.id == job_id)
        result = await session.execute(stmt)
        job = result.scalar_one()
        assert job.status == "completed"
        
        # No duplicate jobs for same pain_point + stage
        stmt = select(func.count()).select_from(LLMProcessingJob).where(
            LLMProcessingJob.pain_point_id == pp_id,
            LLMProcessingJob.stage == "classify"
        )
        result = await session.execute(stmt)
        count = result.scalar()
        assert count == 1
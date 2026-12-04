import pytest
from unittest.mock import AsyncMock, patch, MagicMock, PropertyMock
from uuid import uuid4, UUID
from datetime import datetime, timezone, timedelta
from app.worker import Worker
from app.db.models import PainPointDB, LLMProcessingJob
from app.db.session import get_session
from sqlalchemy import select, func


class TestWorkerIngestion:
    """Tests for ingestion cycle error isolation and dedup."""

    @pytest.mark.asyncio
    async def test_ingestion_error_isolation(self, db):
        """One connector failing must not stop the others."""
        import os
        os.environ["GPLAY_APP_IDS"] = "com.test"
        
        with patch("app.worker.CFPBClient") as mock_cfpb, \
             patch("app.worker.HNClient") as mock_hn, \
             patch("app.worker.GPPlayClient") as mock_gplay, \
             patch("app.worker.RSSClient") as mock_rss:

            mock_cfpb.return_value.fetch_all = AsyncMock(side_effect=Exception("CFPB API down"))
            mock_cfpb.return_value.close = AsyncMock()
            
            mock_hn_instance = AsyncMock()
            mock_hn_instance.fetch_all = AsyncMock(return_value=[])
            mock_hn_instance.close = AsyncMock()
            mock_hn.return_value = mock_hn_instance

            mock_gplay_instance = AsyncMock()
            mock_gplay_instance.fetch_all = AsyncMock(return_value=[])
            mock_gplay_instance.close = AsyncMock()
            mock_gplay.return_value = mock_gplay_instance

            mock_rss_instance = AsyncMock()
            mock_rss_instance.fetch_all = AsyncMock(return_value=[])
            mock_rss_instance.__aenter__ = AsyncMock(return_value=mock_rss_instance)
            mock_rss_instance.__aexit__ = AsyncMock()
            mock_rss.return_value = mock_rss_instance

            worker = Worker(run_once=True)
            await worker.run_ingestion_cycle()

            mock_cfpb.return_value.fetch_all.assert_called_once()
            mock_hn_instance.fetch_all.assert_called_once()
            mock_gplay_instance.fetch_all.assert_called_once()
            mock_rss_instance.fetch_all.assert_called_once()

    @pytest.mark.asyncio
    async def test_dedup_prevents_duplicates_on_second_ingestion(self, db):
        """Running ingestion twice should not create duplicates."""
        from app.connectors.hn_algolia.mapper import map_hit
        
        mock_hits = [{
            "objectID": "test-123",
            "title": "Test title",
            "story_text": "Test body",
            "created_at_i": int(datetime.now(timezone.utc).timestamp()),
            "author": "testuser",
            "url": "https://example.com"
        }]

        with patch("app.worker.HNClient") as mock_hn:
            mock_hn_instance = AsyncMock()
            mock_hn_instance.fetch_all = AsyncMock(return_value=mock_hits)
            mock_hn_instance.close = AsyncMock()
            mock_hn.return_value = mock_hn_instance

            worker = Worker(run_once=True)
            
            await worker._run_hn_algolia_ingestion("2024-01-01", "2024-01-02")
            await worker._run_hn_algolia_ingestion("2024-01-01", "2024-01-02")

            async for session in get_session():
                stmt = select(func.count()).select_from(PainPointDB).where(
                    PainPointDB.source == "hn_algolia",
                    PainPointDB.source_id == "test-123"
                )
                result = await session.execute(stmt)
                count = result.scalar()
                assert count == 1


class TestWorkerClassification:
    """Tests for classification cycle."""

    @pytest.mark.asyncio
    async def test_batch_limit_respected(self, db):
        """Classification should respect batch_size limit."""
        async for session in get_session():
            for i in range(25):
                pp = PainPointDB(
                    source_id=f"test-{i}",
                    source="test",
                    segment="bottom",
                    domain="finance",
                    title=f"Issue {i}",
                    body=f"Body {i}",
                    dedup_hash=f"hash-{i}",
                    llm_status="pending"
                )
                session.add(pp)
            await session.commit()

        worker = Worker(classification_batch_size=10, run_once=True)
        
        with patch("app.worker.classify_pain_point") as mock_classify, \
             patch("app.worker.extract_themes") as mock_extract:
            
            mock_classify.return_value = MagicMock(
                sentiment_score=0.5, category="billing", urgency="high", confidence=0.9
            )
            mock_extract.return_value = MagicMock(themes=["pricing"], primary_theme="pricing")
            
            await worker.run_classification_cycle()

            assert mock_classify.call_count == 10

    @pytest.mark.asyncio
    async def test_pending_to_completed_flow(self, db):
        """Pain point should go from pending -> completed after classification."""
        async for session in get_session():
            pp = PainPointDB(
                source_id="test-flow",
                source="test",
                segment="bottom",
                domain="finance",
                title="Billing issue",
                body="Charged twice",
                dedup_hash="hash-flow",
                llm_status="pending"
            )
            session.add(pp)
            await session.commit()
            await session.refresh(pp)
            pp_id = pp.id

        worker = Worker(classification_batch_size=20, run_once=True)
        
        with patch("app.worker.classify_pain_point") as mock_classify, \
             patch("app.worker.extract_themes") as mock_extract:
            
            mock_classify.return_value = MagicMock(
                sentiment_score=0.5, category="billing", urgency="high", confidence=0.9
            )
            mock_extract.return_value = MagicMock(themes=["pricing"], primary_theme="pricing")
            
            await worker.run_classification_cycle()

        async for session in get_session():
            stmt = select(PainPointDB).where(PainPointDB.id == pp_id)
            result = await session.execute(stmt)
            pp = result.scalar_one()
            assert pp.llm_status == "completed"
            assert pp.category == "billing"
            assert pp.urgency == "high"
            assert pp.themes == ["pricing"]

    @pytest.mark.asyncio
    async def test_pending_to_failed_on_llm_failure(self, db):
        """Pain point should go to failed on persistent LLM failure."""
        async for session in get_session():
            pp = PainPointDB(
                source_id="test-fail",
                source="test",
                segment="bottom",
                domain="finance",
                title="Test",
                body="Test body",
                dedup_hash="hash-fail",
                llm_status="pending"
            )
            session.add(pp)
            await session.commit()
            await session.refresh(pp)
            pp_id = pp.id

        worker = Worker(classification_batch_size=20, run_once=True)
        
        with patch("app.worker.classify_pain_point", side_effect=Exception("LLM API down")):
            await worker.run_classification_cycle()

        async for session in get_session():
            stmt = select(PainPointDB).where(PainPointDB.id == pp_id)
            result = await session.execute(stmt)
            pp = result.scalar_one()
            assert pp.llm_status == "failed"

    @pytest.mark.asyncio
    async def test_out_of_range_sentiment_sets_failed(self, db):
        """Out of range sentiment should set llm_status to failed (not clamped)."""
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

        worker = Worker(classification_batch_size=20, run_once=True)
        
        with patch("app.worker.classify_pain_point", side_effect=ValueError("out_of_range_sentiment")):
            await worker.run_classification_cycle()

        async for session in get_session():
            stmt = select(PainPointDB).where(PainPointDB.id == pp_id)
            result = await session.execute(stmt)
            pp = result.scalar_one()
            assert pp.llm_status == "failed"


class TestWorkerScheduler:
    """Tests for scheduler behavior."""

    @pytest.mark.asyncio
    async def test_once_exits_cleanly(self, db):
        """--once flag should run one cycle and exit."""
        worker = Worker(run_once=True)
        
        with patch.object(worker, "run_ingestion_cycle", new_callable=AsyncMock) as mock_ingest, \
             patch.object(worker, "run_classification_cycle", new_callable=AsyncMock) as mock_classify:
            
            await worker.run()
            
            mock_ingest.assert_called_once()
            mock_classify.assert_called_once()

    @pytest.mark.asyncio
    async def test_continuous_loop_runs_multiple_cycles(self, db):
        """Continuous mode should run cycles based on intervals."""
        worker = Worker(
            ingestion_interval_hours=0,
            classification_interval_minutes=0,
            run_once=False
        )
        # Manually trigger shutdown after one iteration
        call_count = {"ingest": 0, "classify": 0}
        
        def mock_should_run_ingestion():
            call_count["ingest"] += 1
            return call_count["ingest"] <= 1
        
        def mock_should_run_classification():
            call_count["classify"] += 1
            return call_count["classify"] <= 1
        
        worker.should_run_ingestion = mock_should_run_ingestion
        worker.should_run_classification = mock_should_run_classification
        
        with patch.object(worker, "run_ingestion_cycle", new_callable=AsyncMock) as mock_ingest, \
             patch.object(worker, "run_classification_cycle", new_callable=AsyncMock) as mock_classify, \
             patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            
            await worker.run()
            
            assert mock_ingest.call_count >= 1
            assert mock_classify.call_count >= 1
            assert mock_classify.call_count >= 1


class TestWorkerCLI:
    """Tests for CLI argument parsing."""

    def test_cli_defaults(self):
        """CLI should have correct default values."""
        import sys
        sys.argv = ["worker"]
        
        worker = Worker()
        assert worker.ingestion_interval == timedelta(hours=6)
        assert worker.classification_interval == timedelta(minutes=5)
        assert worker.classification_batch_size == 20
        assert worker.run_once is False

    def test_cli_custom_values(self):
        """CLI should accept custom interval values."""
        import sys
        sys.argv = ["worker", "--ingestion-interval-hours", "12", 
                    "--classification-interval-minutes", "10",
                    "--batch-size", "50",
                    "--once"]
        
        from app.worker import main
        with patch("app.worker.Worker") as mock_worker_class, \
             patch("asyncio.run") as mock_run:
            
            mock_worker = AsyncMock()
            mock_worker_class.return_value = mock_worker
            
            try:
                main()
            except SystemExit:
                pass
            
            mock_worker_class.assert_called_once_with(
                ingestion_interval_hours=12,
                classification_interval_minutes=10,
                classification_batch_size=50,
                run_once=True
            )
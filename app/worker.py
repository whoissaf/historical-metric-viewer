import asyncio
import argparse
import logging
import signal
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

from app.db.session import get_session
from app.db.models import PainPointDB, LLMProcessingJob
from app.connectors.cfpb.client import CFPBClient, CFPBConfig
from app.connectors.hn_algolia.client import HNClient
from app.connectors.google_play.client import GPPlayClient
from app.connectors.elite_rss.client import RSSClient
from app.connectors.cfpb.mapper import map_complaint
from app.connectors.hn_algolia.mapper import map_hit
from app.connectors.google_play.mapper import map_review
from app.connectors.elite_rss.mapper import map_entry
from app.tasks.classification import classify_pain_point
from app.tasks.theme_extraction import extract_themes
from app.services.intelligence.patterns import detect_cross_segment_patterns
from app.schemas.intelligence import PatternDetectionRequest
from sqlalchemy import select, update
from app.config import settings

logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class Worker:
    def __init__(
        self,
        ingestion_interval_hours: int = 6,
        classification_interval_minutes: int = 5,
        classification_batch_size: int = 20,
        run_once: bool = False,
    ):
        self.ingestion_interval = timedelta(hours=ingestion_interval_hours)
        self.classification_interval = timedelta(minutes=classification_interval_minutes)
        self.classification_batch_size = classification_batch_size
        self.run_once = run_once
        self._shutdown = False
        
        self._last_ingestion: Optional[datetime] = None
        self._last_classification: Optional[datetime] = None

    async def run_ingestion_cycle(self):
        logger.info("Starting ingestion cycle")
        
        since = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
        until = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        connectors = [
            ("CFPB", self._run_cfpb_ingestion, (since, until)),
            ("HN Algolia", self._run_hn_algolia_ingestion, (since, until)),
            ("Google Play", self._run_google_play_ingestion, ()),
            ("Elite RSS", self._run_elite_rss_ingestion, (since, until)),
        ]
        
        for name, func, args in connectors:
            try:
                logger.info(f"Running {name} ingestion...")
                await func(*args)
                logger.info(f"{name} ingestion completed")
            except Exception as e:
                logger.error(f"{name} ingestion failed: {e}", exc_info=True)
        
        self._last_ingestion = datetime.now(timezone.utc)
        logger.info("Ingestion cycle completed")

    async def _run_cfpb_ingestion(self, since: str, until: str):
        client = CFPBClient()
        try:
            complaints = await client.fetch_all(since, until)
            logger.info(f"Fetched {len(complaints)} complaints from CFPB")
            await self._upsert_pain_points("cfpb", complaints, map_complaint)
        finally:
            await client.close()

    async def _run_hn_algolia_ingestion(self, since: str, until: str):
        client = HNClient()
        try:
            hits = await client.fetch_all(since, until)
            logger.info(f"Fetched {len(hits)} hits from HN Algolia")
            await self._upsert_pain_points("hn_algolia", hits, map_hit)
        finally:
            await client.close()

    async def _run_google_play_ingestion(self):
        import os
        app_ids = os.getenv("GPLAY_APP_IDS", "").split(",")
        app_ids = [x.strip() for x in app_ids if x.strip()]
        
        if not app_ids:
            logger.warning("No Google Play app IDs configured, skipping")
            return
        
        client = GPPlayClient()
        try:
            reviews = await client.fetch_all(app_ids, 100)
            logger.info(f"Fetched {len(reviews)} reviews from Google Play")
            await self._upsert_pain_points("google_play", reviews, lambda r: map_review(r, r.get("app_id", "")))
        finally:
            await client.close()

    async def _run_elite_rss_ingestion(self, since: str, until: str):
        async with RSSClient() as client:
            entries = await client.fetch_all(since, until)
            logger.info(f"Fetched {len(entries)} entries from Elite RSS feeds")
            await self._upsert_pain_points(
                "elite_rss",
                entries,
                lambda e: map_entry(e, e.get("_feed_config", {}))
            )

    async def _upsert_pain_points(self, source: str, items: list, mapper):
        if not items:
            return
        
        inserted = 0
        updated = 0
        
        async for session in get_session():
            for item in items:
                pain_point = mapper(item)
                
                stmt = select(PainPointDB).where(
                    PainPointDB.source == source,
                    PainPointDB.source_id == pain_point.source_id
                )
                result = await session.execute(stmt)
                existing = result.scalar_one_or_none()
                
                if existing:
                    existing.title = pain_point.title
                    existing.body = pain_point.body
                    existing.segment = pain_point.segment
                    existing.domain = pain_point.domain
                    existing.subdomain = pain_point.subdomain
                    existing.dedup_hash = pain_point.dedup_hash
                    existing.meta = pain_point.metadata
                    existing.llm_status = "pending"
                    updated += 1
                else:
                    db_obj = PainPointDB(
                        source_id=pain_point.source_id,
                        source=pain_point.source,
                        segment=pain_point.segment,
                        domain=pain_point.domain,
                        subdomain=pain_point.subdomain,
                        title=pain_point.title,
                        body=pain_point.body,
                        dedup_hash=pain_point.dedup_hash,
                        llm_status=pain_point.llm_status,
                        meta=pain_point.metadata,
                    )
                    session.add(db_obj)
                    inserted += 1
            
            await session.commit()
        
        logger.info(f"{source}: Inserted {inserted}, Updated {updated}")

    async def run_classification_cycle(self):
        logger.info("Starting classification cycle")
        
        async for session in get_session():
            stmt = select(PainPointDB).where(
                PainPointDB.llm_status == "pending"
            ).order_by(PainPointDB.created_at).limit(self.classification_batch_size)
            
            result = await session.execute(stmt)
            pain_points = result.scalars().all()
            
            if not pain_points:
                logger.info("No pending pain points to classify")
                return
            
            logger.info(f"Classifying {len(pain_points)} pain points")
            
            for pp in pain_points:
                try:
                    await self._process_classification(pp, session)
                except Exception as e:
                    logger.error(f"Failed to classify pain point {pp.id}: {e}", exc_info=True)
                    pp.llm_status = "failed"
                    await session.commit()
            
            await session.commit()
            
            if pain_points:
                await self._trigger_pattern_detection(session)
        
        self._last_classification = datetime.now(timezone.utc)
        logger.info("Classification cycle completed")

    async def _process_classification(self, pp: PainPointDB, session):
        pp.llm_status = "processing"
        await session.commit()
        
        try:
            classification = await classify_pain_point(pp)
            
            pp.sentiment_score = str(classification.sentiment_score)
            pp.category = classification.category
            pp.urgency = classification.urgency
            pp.confidence = str(classification.confidence)
            pp.llm_status = "processing"
            
            themes_result = await extract_themes(pp)
            pp.themes = themes_result.themes
            pp.llm_status = "completed"
            
            logger.info(f"Classified pain point {pp.id}: {classification.category}/{classification.urgency}")
            
        except ValueError as e:
            if str(e) == "out_of_range_sentiment":
                pp.llm_status = "failed"
                logger.warning(f"Out of range sentiment for pain point {pp.id}")
            else:
                raise
        except Exception as e:
            pp.llm_status = "failed"
            logger.error(f"Classification failed for pain point {pp.id}: {e}")
            raise

    async def _trigger_pattern_detection(self, session):
        try:
            request = PatternDetectionRequest(
                time_window_days=7,
                min_support=3,
                min_confidence=0.5
            )
            response = await detect_cross_segment_patterns(session, request)
            if response.patterns_found > 0:
                logger.info(f"Pattern detection found {response.patterns_found} new patterns")
            else:
                logger.debug("Pattern detection found no new patterns")
        except Exception as e:
            logger.error(f"Pattern detection failed: {e}", exc_info=True)

    def should_run_ingestion(self) -> bool:
        if self._last_ingestion is None:
            return True
        return datetime.now(timezone.utc) - self._last_ingestion >= self.ingestion_interval

    def should_run_classification(self) -> bool:
        if self._last_classification is None:
            return True
        return datetime.now(timezone.utc) - self._last_classification >= self.classification_interval

    async def run(self):
        logger.info("Worker starting")
        logger.info(f"Ingestion interval: {self.ingestion_interval}")
        logger.info(f"Classification interval: {self.classification_interval}")
        logger.info(f"Classification batch size: {self.classification_batch_size}")
        
        def signal_handler(signum, frame):
            logger.info("Shutdown signal received")
            self._shutdown = True
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        while not self._shutdown:
            try:
                if self.should_run_ingestion():
                    await self.run_ingestion_cycle()
                
                if self.should_run_classification():
                    await self.run_classification_cycle()
                
                if self.run_once:
                    logger.info("--once flag set, exiting after single cycle")
                    break
                
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"Worker cycle error: {e}", exc_info=True)
                await asyncio.sleep(30)
        
        logger.info("Worker stopped")


def main():
    parser = argparse.ArgumentParser(description="GCIS Worker - Ingestion and Classification")
    parser.add_argument("--once", action="store_true", help="Run single cycle then exit")
    parser.add_argument("--ingestion-interval-hours", type=int, default=6, help="Ingestion interval in hours")
    parser.add_argument("--classification-interval-minutes", type=int, default=5, help="Classification interval in minutes")
    parser.add_argument("--batch-size", type=int, default=20, help="Classification batch size")
    parser.add_argument("--log-level", type=str, default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    
    args = parser.parse_args()
    
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    worker = Worker(
        ingestion_interval_hours=args.ingestion_interval_hours,
        classification_interval_minutes=args.classification_interval_minutes,
        classification_batch_size=args.batch_size,
        run_once=args.once,
    )
    
    asyncio.run(worker.run())


if __name__ == "__main__":
    main()
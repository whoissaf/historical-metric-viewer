import asyncio
import sys
import argparse
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import get_session
from app.db.models import PainPointDB
from app.connectors.elite_rss.client import RSSClient
from app.connectors.elite_rss.mapper import map_entry
from sqlalchemy import select

async def run_elite_rss_ingestion(since: str, until: str):
    async with RSSClient() as client:
        try:
            entries = await client.fetch_all(since, until)
            print(f"Fetched {len(entries)} entries from Elite RSS feeds")
            
            inserted = 0
            updated = 0
            
            async for session in get_session():
                for entry in entries:
                    feed_config = entry.get("_feed_config", {})
                    pain_point = map_entry(entry, feed_config)
                    
                    stmt = select(PainPointDB).where(
                        PainPointDB.source == "elite_rss",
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
            
            print(f"Inserted: {inserted}, Updated: {updated}")
            return True
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--since", required=True)
    parser.add_argument("--until", required=True)
    args = parser.parse_args()
    
    success = asyncio.run(run_elite_rss_ingestion(args.since, args.until))
    sys.exit(0 if success else 1)
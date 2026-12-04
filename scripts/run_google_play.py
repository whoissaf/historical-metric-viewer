import asyncio
import sys
import argparse
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import get_session
from app.db.models import PainPointDB
from app.connectors.google_play.client import GPPlayClient
from app.connectors.google_play.mapper import map_review
from sqlalchemy import select

async def run_google_play_ingestion(apps: str = None, count: int = 100):
    app_ids = apps.split(",") if apps else os.getenv("GPLAY_APP_IDS", "").split(",")
    app_ids = [x.strip() for x in app_ids if x.strip()]
    
    if not app_ids:
        print("No app IDs provided", file=sys.stderr)
        return False
    
    client = GPPlayClient()
    try:
        reviews = await client.fetch_all(app_ids, count)
        print(f"Fetched {len(reviews)} reviews from Google Play")
        
        inserted = 0
        updated = 0
        
        async for session in get_session():
            for review in reviews:
                app_id = review.get("app_id", "")
                pain_point = map_review(review, app_id)
                
                stmt = select(PainPointDB).where(
                    PainPointDB.source == "google_play",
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
    finally:
        await client.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apps", required=False)
    parser.add_argument("--count", type=int, default=100)
    args = parser.parse_args()
    
    success = asyncio.run(run_google_play_ingestion(args.apps, args.count))
    sys.exit(0 if success else 1)
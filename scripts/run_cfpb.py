import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import get_session
from app.db.models import PainPointDB
from app.connectors.cfpb.client import CFPBClient, CFPBConfig
from app.connectors.cfpb.mapper import map_complaint
from sqlalchemy import select
import asyncio
import sys
import argparse

async def run_cfpb_ingestion(since: str, until: str):
    client = CFPBClient()
    try:
        complaints = await client.fetch_all(since, until)
        print(f"Fetched {len(complaints)} complaints from CFPB")
        
        inserted = 0
        updated = 0
        
        async for session in get_session():
            for complaint in complaints:
                pain_point = map_complaint(complaint)
                
                # Check if exists
                stmt = select(PainPointDB).where(
                    PainPointDB.source == "cfpb",
                    PainPointDB.source_id == pain_point.source_id
                )
                result = await session.execute(stmt)
                existing = result.scalar_one_or_none()
                
                if existing:
                    # Update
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
                    # Insert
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
    parser.add_argument("--since", required=True)
    parser.add_argument("--until", required=True)
    args = parser.parse_args()
    
    success = asyncio.run(run_cfpb_ingestion(args.since, args.until))
    sys.exit(0 if success else 1)
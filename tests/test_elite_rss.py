import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.connectors.elite_rss.mapper import map_entry, strip_html
from app.connectors.elite_rss.feeds import FEEDS
from app.connectors.elite_rss.client import RSSClient, RSSConfig
from app.schemas.pain_point import PainPoint
from app.db.models import PainPointDB
from app.db.session import get_session
from sqlalchemy import select, func
from datetime import datetime, timezone


def test_strip_html():
    assert strip_html("<p>Hello</p>") == "Hello"
    assert strip_html("<div>Test</div>") == "Test"
    assert strip_html("No HTML") == "No HTML"
    assert strip_html("") == ""


def test_map_entry_hn():
    feed_config = FEEDS[0]
    entry = {
        "link": "https://news.ycombinator.com/item?id=123",
        "title": "HN Post",
        "summary": "<p>This is a summary</p>",
        "author": "user123",
        "published": "2024-01-01T00:00:00Z",
        "_feed_config": feed_config,
    }

    pp = map_entry(entry, feed_config)

    assert isinstance(pp, PainPoint)
    assert pp.source_id == "https://news.ycombinator.com/item?id=123"
    assert pp.source == "elite_rss"
    assert pp.segment == "elite"
    assert pp.domain == "technology"
    assert pp.subdomain == "hacker_news"
    assert pp.title == "HN Post"
    assert pp.body == "This is a summary"
    assert pp.metadata["subdomain"] == "hacker_news"


def test_map_entry_verge():
    feed_config = FEEDS[1]
    entry = {
        "link": "https://theverge.com/article",
        "title": "Verge Article",
        "description": "Description here",
        "author": "author1",
        "_feed_config": feed_config,
    }

    pp = map_entry(entry, feed_config)

    assert pp.subdomain == "consumer_tech"


def test_map_entry_missing_summary():
    feed_config = FEEDS[0]
    entry = {
        "link": "https://example.com",
        "title": "No Summary",
        "content": [{"value": "<p>Content value</p>"}],
        "_feed_config": feed_config,
    }

    pp = map_entry(entry, feed_config)

    assert pp.body == "Content value"


def test_map_entry_fallback():
    feed_config = FEEDS[0]
    entry = {
        "id": "fallback-id",
        "title": "Fallback",
        "_feed_config": feed_config,
    }

    pp = map_entry(entry, feed_config)

    assert pp.source_id == "fallback-id"
    assert pp.body == ""


def test_map_entry_deterministic_hash():
    feed_config = FEEDS[0]
    entry = {
        "link": "https://example.com",
        "title": "Test",
        "summary": "Test body",
        "_feed_config": feed_config,
    }

    pp1 = map_entry(entry, feed_config)
    pp2 = map_entry(entry, feed_config)

    assert pp1.dedup_hash == pp2.dedup_hash


SAMPLE_RSS_ENTRIES = []
for i, feed in enumerate(FEEDS):
    for j in range(2):
        SAMPLE_RSS_ENTRIES.append({
            "link": f"{feed['url']}/entry{i}{j}",
            "title": f"Entry {i}-{j} from {feed['subdomain']}",
            "summary": f"<p>Summary for entry {i}-{j}</p>",
            "author": f"author{i}{j}",
            "published": "2024-01-15T10:00:00Z",
            "_feed_config": feed,
            "_published_dt": datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
        })


@pytest.mark.asyncio
async def test_ingestion_end_to_end(db, monkeypatch):
    from scripts.run_elite_rss import run_elite_rss_ingestion

    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_RSS_ENTRIES)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    monkeypatch.setattr("scripts.run_elite_rss.RSSClient", lambda *a, **kw: mock_client)

    result = await run_elite_rss_ingestion(since="2024-01-01", until="2024-01-31")

    assert result is True

    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count = count_result.scalar()
        assert count == 10

        stmt = select(PainPointDB).where(PainPointDB.source == "elite_rss")
        result = await session.execute(stmt)
        rows = result.scalars().all()

        assert len(rows) == 10
        for row in rows:
            assert row.source == "elite_rss"
            assert row.segment == "elite"
            assert row.domain == "technology"
            assert row.llm_status == "pending"
            assert row.source_id is not None
            assert row.dedup_hash is not None
            assert len(row.dedup_hash) == 64


@pytest.mark.asyncio
async def test_ingestion_idempotent(db, monkeypatch):
    from scripts.run_elite_rss import run_elite_rss_ingestion

    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_RSS_ENTRIES)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    monkeypatch.setattr("scripts.run_elite_rss.RSSClient", lambda *a, **kw: mock_client)

    result1 = await run_elite_rss_ingestion(since="2024-01-01", until="2024-01-31")
    assert result1 is True

    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count1 = count_result.scalar()
        assert count1 == 10

    result2 = await run_elite_rss_ingestion(since="2024-01-01", until="2024-01-31")
    assert result2 is True

    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count2 = count_result.scalar()
        assert count2 == 10


@pytest.mark.asyncio
async def test_feed_failure_isolation(db, monkeypatch, caplog):
    import logging
    from scripts.run_elite_rss import run_elite_rss_ingestion
    from app.connectors.elite_rss.client import RSSClient, RSSConfig

    class MockRSSClient:
        def __init__(self, config=None):
            self.config = config or RSSConfig()

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def fetch_all(self, since, until):
            entries = []
            for feed_config in self.config.feeds:
                if feed_config["url"] == "https://www.ben-evans.com/feed":
                    logging.error(f"Failed to fetch feed {feed_config['url']}: Connection refused")
                    continue
                for j in range(2):
                    entries.append({
                        "link": f"{feed_config['url']}/entry{j}",
                        "title": f"Entry {j} from {feed_config['subdomain']}",
                        "summary": f"<p>Summary for entry {j}</p>",
                        "author": f"author{j}",
                        "published": "2024-01-15T10:00:00Z",
                        "_feed_config": feed_config,
                        "_published_dt": datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
                    })
            return entries

    monkeypatch.setattr("scripts.run_elite_rss.RSSClient", MockRSSClient)

    with caplog.at_level("ERROR"):
        result = await run_elite_rss_ingestion(since="2024-01-01", until="2024-01-31")

    assert result is True

    from app.db.session import get_session
    from sqlalchemy import select, func
    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count = count_result.scalar()
        assert count == 8

    error_logs = [record for record in caplog.records if record.levelname == "ERROR"]
    assert len(error_logs) >= 1
    assert any("Failed to fetch feed" in log.message for log in error_logs)


@pytest.mark.asyncio
async def test_ingestion_integration_real_db(db, monkeypatch):
    from scripts.run_elite_rss import run_elite_rss_ingestion

    single_entry = [{
        "link": "https://news.ycombinator.com/item?id=999",
        "title": "HN Test Post",
        "summary": "<p>This is a test summary</p>",
        "author": "testauthor",
        "published": "2024-01-15T10:00:00Z",
        "_feed_config": FEEDS[0],
        "_published_dt": datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
    }]

    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=single_entry)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    monkeypatch.setattr("scripts.run_elite_rss.RSSClient", lambda *a, **kw: mock_client)

    result = await run_elite_rss_ingestion(since="2024-01-01", until="2024-01-31")

    assert result is True

    async for session in get_session():
        stmt = select(PainPointDB).where(PainPointDB.source == "elite_rss")
        result = await session.execute(stmt)
        row = result.scalar_one()

        assert row.source_id == "https://news.ycombinator.com/item?id=999"
        assert row.source == "elite_rss"
        assert row.segment == "elite"
        assert row.domain == "technology"
        assert row.subdomain == "hacker_news"
        assert row.title == "HN Test Post"
        assert row.body == "This is a test summary"
        assert row.dedup_hash is not None
        assert len(row.dedup_hash) == 64
        assert row.llm_status == "pending"
        assert row.meta["subdomain"] == "hacker_news"
        assert row.meta["author"] == "testauthor"
        assert row.meta["published"] == "2024-01-15T10:00:00Z"
        assert row.meta["feed_url"] == "https://news.ycombinator.com/rss"
        assert row.created_at is not None
        assert row.updated_at is not None
import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from app.connectors.hn_algolia.mapper import map_hit, determine_subdomain
from app.connectors.hn_algolia.client import HNClient, HNConfig
from app.schemas.pain_point import PainPoint
from app.db.models import PainPointDB
from sqlalchemy import select

def test_determine_subdomain_frontend():
    assert determine_subdomain("React 19 release", "React 19 is out") == "frontend"
    assert determine_subdomain("Vue 3.4", "New Vue features") == "frontend"
    assert determine_subdomain("CSS Grid", "Using CSS grid") == "frontend"

def test_determine_subdomain_backend():
    assert determine_subdomain("PostgreSQL 16", "PostgreSQL performance") == "backend"
    assert determine_subdomain("API design", "REST API best practices") == "backend"
    assert determine_subdomain("Redis cache", "Using Redis") == "backend"

def test_determine_subdomain_devops():
    assert determine_subdomain("Kubernetes 1.28", "K8s upgrade") == "devops"
    assert determine_subdomain("Docker build", "Docker optimization") == "devops"
    assert determine_subdomain("AWS deployment", "Deploy to AWS") == "devops"

def test_determine_subdomain_ai_ml():
    assert determine_subdomain("GPT-5 announced", "New GPT model") == "ai_ml"
    assert determine_subdomain("LLM training", "Training transformers") == "ai_ml"
    assert determine_subdomain("Model inference", "Running inference") == "ai_ml"

def test_determine_subdomain_general():
    assert determine_subdomain("Hello world", "Just a test") == "general"
    assert determine_subdomain("Random post", "Nothing special") == "general"

def test_map_hit_story():
    hit = {
        "objectID": "12345",
        "title": "React 19 release",
        "story_text": "React 19 is now available",
        "author": "user123",
        "url": "https://example.com",
        "points": 100,
        "num_comments": 50,
        "created_at_i": 1704067200,
        "_tags": ["story"]
    }
    
    pp = map_hit(hit)
    
    assert isinstance(pp, PainPoint)
    assert pp.source_id == "12345"
    assert pp.source == "hn_algolia"
    assert pp.segment == "middle"
    assert pp.domain == "technology"
    assert pp.subdomain == "frontend"
    assert pp.title == "React 19 release"
    assert pp.body == "React 19 is now available"
    assert pp.dedup_hash is not None
    assert len(pp.dedup_hash) == 64
    assert pp.metadata["subdomain"] == "frontend"

def test_map_hit_comment():
    hit = {
        "objectID": "67890",
        "comment_text": "Great release!",
        "author": "commenter",
        "story_id": "12345",
        "parent_id": None,
        "created_at_i": 1704067300,
        "_tags": ["comment"]
    }
    
    pp = map_hit(hit)
    
    assert pp.source_id == "67890"
    assert pp.title == "HN Comment 67890"
    assert pp.body == "Great release!"

def test_map_hit_missing_fields():
    hit = {
        "objectID": "99999",
    }
    
    pp = map_hit(hit)
    
    assert pp.source_id == "99999"
    assert pp.title == "HN Comment 99999"
    assert pp.body == ""
    assert pp.subdomain == "general"

def test_map_hit_deterministic_hash():
    hit = {
        "objectID": "123",
        "title": "Test",
        "story_text": "Test body",
    }
    
    pp1 = map_hit(hit)
    pp2 = map_hit(hit)
    
    assert pp1.dedup_hash == pp2.dedup_hash


@pytest.mark.asyncio
async def test_ingestion_end_to_end(db, monkeypatch):
    sample_hits = [
        {
            "objectID": "111",
            "title": "React 19 release",
            "story_text": "React 19 is now available",
            "author": "user1",
            "url": "https://example.com/react19",
            "points": 150,
            "num_comments": 42,
            "created_at_i": 1704067200,
            "_tags": ["story"]
        },
        {
            "objectID": "222",
            "comment_text": "Great release!",
            "author": "commenter1",
            "story_id": "111",
            "parent_id": None,
            "created_at_i": 1704067300,
            "_tags": ["comment"]
        }
    ]
    
    mock_client = AsyncMock(spec=HNClient)
    mock_client.fetch_all.return_value = sample_hits
    mock_client.close = AsyncMock()
    
    async def mock_get_session():
        from app.db.session import get_session
        async for session in get_session():
            yield session
    
    with patch("scripts.run_hn_algolia.HNClient", return_value=mock_client):
        from scripts.run_hn_algolia import run_hn_algolia_ingestion
        success = await run_hn_algolia_ingestion("2024-01-01", "2024-01-02", "story,comment")
    
    assert success is True
    mock_client.fetch_all.assert_called_once_with("2024-01-01", "2024-01-02", "story,comment")
    mock_client.close.assert_called_once()
    
    async for session in mock_get_session():
        stmt = select(PainPointDB).where(PainPointDB.source == "hn_algolia")
        result = await session.execute(stmt)
        rows = result.scalars().all()
    
    assert len(rows) == 2
    source_ids = {r.source_id for r in rows}
    assert source_ids == {"111", "222"}
    for r in rows:
        assert r.source == "hn_algolia"
        assert r.segment == "middle"
        assert r.domain == "technology"
        assert r.dedup_hash is not None
        assert len(r.dedup_hash) == 64
        assert r.meta["subdomain"] in ("frontend", "general")
        assert r.llm_status == "pending"


@pytest.mark.asyncio
async def test_ingestion_idempotent(db, monkeypatch):
    sample_hits = [
        {
            "objectID": "111",
            "title": "React 19 release",
            "story_text": "React 19 is now available",
            "author": "user1",
            "url": "https://example.com/react19",
            "points": 150,
            "num_comments": 42,
            "created_at_i": 1704067200,
            "_tags": ["story"]
        }
    ]
    
    mock_client = AsyncMock(spec=HNClient)
    mock_client.fetch_all.return_value = sample_hits
    mock_client.close = AsyncMock()
    
    with patch("scripts.run_hn_algolia.HNClient", return_value=mock_client):
        from scripts.run_hn_algolia import run_hn_algolia_ingestion
        success1 = await run_hn_algolia_ingestion("2024-01-01", "2024-01-02", "story,comment")
        success2 = await run_hn_algolia_ingestion("2024-01-01", "2024-01-02", "story,comment")
    
    assert success1 is True
    assert success2 is True
    
    from app.db.session import get_session
    async for session in get_session():
        stmt = select(PainPointDB).where(PainPointDB.source == "hn_algolia")
        result = await session.execute(stmt)
        rows = result.scalars().all()
    
    assert len(rows) == 1
    assert rows[0].source_id == "111"


@pytest.mark.asyncio
async def test_rate_limiter_token_bucket(monkeypatch):
    config = HNConfig(page_size=10, max_pages=1)
    client = HNClient(config)
    
    original_time = 1000.0
    loop = asyncio.get_event_loop()
    loop.time = lambda: original_time
    
    client.tokens = 100
    client.last_refill = original_time
    
    for _ in range(100):
        await client._rate_limit()
    
    assert client.tokens == 0
    
    loop.time = lambda: original_time + 0.5
    client.last_refill = original_time
    
    await client._rate_limit()
    
    assert client.tokens > 0
    
    client.tokens = 0
    loop.time = lambda: original_time + 1.0
    client.last_refill = original_time
    
    await client._rate_limit()
    
    assert client.tokens == 9
    
    await client.close()


@pytest.mark.asyncio
async def test_ingestion_integration_real_db(db, monkeypatch):
    sample_hits = [
        {
            "objectID": "story_1",
            "title": "PostgreSQL 16 performance improvements",
            "story_text": "PostgreSQL 16 brings significant performance gains",
            "author": "dbadmin",
            "url": "https://example.com/pg16",
            "points": 200,
            "num_comments": 30,
            "created_at_i": 1704067200,
            "_tags": ["story"]
        },
        {
            "objectID": "comment_1",
            "comment_text": "Amazing improvements for our workload",
            "author": "user123",
            "story_id": "story_1",
            "parent_id": None,
            "created_at_i": 1704067500,
            "_tags": ["comment"]
        },
        {
            "objectID": "story_2",
            "title": "Kubernetes 1.28 upgrade guide",
            "story_text": "Step by step guide for K8s 1.28",
            "author": "devops_eng",
            "url": "https://example.com/k8s128",
            "points": 80,
            "num_comments": 15,
            "created_at_i": 1704153600,
            "_tags": ["story"]
        }
    ]
    
    mock_client = AsyncMock(spec=HNClient)
    mock_client.fetch_all.return_value = sample_hits
    mock_client.close = AsyncMock()
    
    with patch("scripts.run_hn_algolia.HNClient", return_value=mock_client):
        from scripts.run_hn_algolia import run_hn_algolia_ingestion
        success = await run_hn_algolia_ingestion("2024-01-01", "2024-01-03", "story,comment")
    
    assert success is True
    
    from app.db.session import get_session
    async for session in get_session():
        stmt = select(PainPointDB).where(PainPointDB.source == "hn_algolia")
        result = await session.execute(stmt)
        rows = result.scalars().all()
    
    assert len(rows) >= 3
    source_ids = {r.source_id for r in rows}
    assert "story_1" in source_ids
    assert "comment_1" in source_ids
    assert "story_2" in source_ids
    
    for r in rows:
        assert r.source == "hn_algolia"
        assert r.segment == "middle"
        assert r.domain == "technology"
        assert r.dedup_hash is not None
        assert len(r.dedup_hash) == 64
        assert r.meta["subdomain"] in ("backend", "devops", "general")
        assert r.llm_status == "pending"
    
    pg_row = next(r for r in rows if r.source_id == "story_1")
    assert pg_row.meta["subdomain"] == "backend"
    
    k8s_row = next(r for r in rows if r.source_id == "story_2")
    assert k8s_row.meta["subdomain"] == "devops"
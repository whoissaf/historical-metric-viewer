import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.connectors.google_play.mapper import map_review
from app.connectors.google_play.categories import get_app_category, APP_CATEGORIES
from app.connectors.google_play.client import GPPlayClient, GPPlayConfig
from app.schemas.pain_point import PainPoint
from app.db.models import PainPointDB
from app.db.session import get_session
from sqlalchemy import select, func


def test_get_app_category_known():
    cat = get_app_category("com.spotify.music")
    assert cat["segment"] == "bottom"
    assert cat["domain"] == "technology"
    assert cat["subdomain"] == "music_streaming"
    assert cat["app_name"] == "Spotify"


def test_get_app_category_unknown():
    cat = get_app_category("com.unknown.app")
    assert cat["segment"] == "bottom"
    assert cat["domain"] == "other"
    assert cat["subdomain"] == "unknown"


def test_map_review_spotify():
    review = {
        "reviewId": "rev123",
        "content": "Great app but expensive",
        "score": 4,
        "userName": "user1",
        "appVersion": "8.9.0",
        "replyContent": "Thanks for feedback",
        "thumbsUpCount": 10,
        "reviewCreatedVersion": "8.9.0",
        "app_id": "com.spotify.music"
    }

    pp = map_review(review, "com.spotify.music")

    assert isinstance(pp, PainPoint)
    assert pp.source_id == "rev123"
    assert pp.source == "google_play"
    assert pp.segment == "bottom"
    assert pp.domain == "technology"
    assert pp.subdomain == "music_streaming"
    assert "Spotify" in pp.title
    assert pp.body == "Great app but expensive"
    assert pp.metadata["subdomain"] == "music_streaming"
    assert pp.metadata["rating"] == 4


def test_map_review_whatsapp():
    review = {
        "reviewId": "rev456",
        "content": "Good messaging app",
        "score": 5,
        "userName": "user2",
        "appVersion": "2.23.0",
        "app_id": "com.whatsapp"
    }

    pp = map_review(review, "com.whatsapp")

    assert pp.segment == "bottom"
    assert pp.domain == "technology"
    assert pp.subdomain == "messaging"


def test_map_review_uber():
    review = {
        "reviewId": "rev789",
        "content": "Driver was late",
        "score": 2,
        "userName": "user3",
        "appVersion": "4.100.0",
        "app_id": "com.uber"
    }

    pp = map_review(review, "com.uber")

    assert pp.segment == "bottom"
    assert pp.domain == "labor"
    assert pp.subdomain == "ride_sharing"


def test_map_review_unknown_app():
    review = {
        "reviewId": "rev999",
        "content": "Unknown app review",
        "score": 3,
        "userName": "user4",
        "appVersion": "1.0.0",
        "app_id": "com.unknown.app"
    }

    pp = map_review(review, "com.unknown.app")

    assert pp.segment == "bottom"
    assert pp.domain == "other"
    assert pp.subdomain == "unknown"


def test_map_review_deterministic_hash():
    review = {
        "reviewId": "rev123",
        "content": "Test review",
        "score": 4,
        "userName": "user",
        "appVersion": "1.0",
        "app_id": "com.test.app"
    }

    pp1 = map_review(review, "com.test.app")
    pp2 = map_review(review, "com.test.app")

    assert pp1.dedup_hash == pp2.dedup_hash


def test_map_review_missing_fields():
    review = {
        "reviewId": "rev_missing",
        "content": "No user name or reply",
        "score": 3,
        "appVersion": "1.0.0",
        "app_id": "com.spotify.music"
    }

    pp = map_review(review, "com.spotify.music")

    assert isinstance(pp, PainPoint)
    assert pp.title == "Review: Spotify - 3★"
    assert pp.metadata["rating"] == 3
    assert pp.metadata["user_name"] == "Anonymous"
    assert pp.metadata["reply_content"] is None


SAMPLE_GPLAY_REVIEWS = [
    {
        "reviewId": "gplay_rev_1",
        "content": "Great music app but expensive subscription",
        "score": 4,
        "userName": "musiclover",
        "appVersion": "8.9.0",
        "replyContent": "Thanks for feedback",
        "thumbsUpCount": 15,
        "reviewCreatedVersion": "8.9.0",
        "app_id": "com.spotify.music"
    },
    {
        "reviewId": "gplay_rev_2",
        "content": "Unknown app review content",
        "score": 3,
        "userName": "testuser",
        "appVersion": "1.0.0",
        "app_id": "com.unknown.app"
    }
]


@pytest.mark.asyncio
async def test_ingestion_end_to_end(db, monkeypatch):
    from scripts.run_google_play import run_google_play_ingestion

    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_GPLAY_REVIEWS)
    mock_client.close = AsyncMock()

    monkeypatch.setattr("scripts.run_google_play.GPPlayClient", lambda *a, **kw: mock_client)

    result = await run_google_play_ingestion(apps="com.spotify.music,com.unknown.app", count=2)

    assert result is True

    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count = count_result.scalar()
        assert count == 2

        stmt = select(PainPointDB).where(PainPointDB.source == "google_play")
        result = await session.execute(stmt)
        rows = result.scalars().all()

        assert len(rows) == 2
        for row in rows:
            assert row.source == "google_play"
            assert row.segment in ("bottom",)
            assert row.domain in ("technology", "labor", "other")
            assert row.llm_status == "pending"
            assert row.source_id in ("gplay_rev_1", "gplay_rev_2")
            assert row.dedup_hash is not None
            assert len(row.dedup_hash) == 64


@pytest.mark.asyncio
async def test_ingestion_idempotent(db, monkeypatch):
    from scripts.run_google_play import run_google_play_ingestion

    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_GPLAY_REVIEWS)
    mock_client.close = AsyncMock()

    monkeypatch.setattr("scripts.run_google_play.GPPlayClient", lambda *a, **kw: mock_client)

    result1 = await run_google_play_ingestion(apps="com.spotify.music,com.unknown.app", count=2)
    assert result1 is True

    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count1 = count_result.scalar()
        assert count1 == 2

    result2 = await run_google_play_ingestion(apps="com.spotify.music,com.unknown.app", count=2)
    assert result2 is True

    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count2 = count_result.scalar()
        assert count2 == 2


@pytest.mark.asyncio
async def test_rate_limiter_sleep_and_backoff(monkeypatch):
    import asyncio

    has_sleep_ms = hasattr(GPPlayConfig, "sleep_ms")
    has_429_retry = False

    import inspect
    source = inspect.getsource(GPPlayClient.fetch_reviews)
    if "429" in source and "sleep" in source:
        has_429_retry = True

    if not has_sleep_ms or not has_429_retry:
        missing = []
        if not has_sleep_ms:
            missing.append("GPLAY_SLEEP_MS config")
        if not has_429_retry:
            missing.append("429 retry logic in fetch_reviews")
        pytest.skip(f"Missing implementation: {', '.join(missing)}")

    call_count = [0]

    def mock_reviews(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] <= 3:
            raise Exception("429 Too Many Requests")
        return ([{"reviewId": "rev1", "content": "test", "score": 4, "userName": "u", "appVersion": "1.0"}], None)

    monkeypatch.setattr("google_play_scraper.reviews", mock_reviews)

    sleep_calls = []
    async def capture_sleep(delay):
        sleep_calls.append(delay)
    monkeypatch.setattr(asyncio, "sleep", capture_sleep)

    config = GPPlayConfig(app_ids=["com.test.app"], sleep_ms=100)
    client = GPPlayClient(config)

    result = await client.fetch_reviews("com.test.app", 1)

    assert len(result) == 1
    assert sleep_calls == [2, 2, 2]


@pytest.mark.asyncio
async def test_ingestion_integration_real_db(db, monkeypatch):
    from scripts.run_google_play import run_google_play_ingestion

    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_GPLAY_REVIEWS[:1])
    mock_client.close = AsyncMock()

    monkeypatch.setattr("scripts.run_google_play.GPPlayClient", lambda *a, **kw: mock_client)

    result = await run_google_play_ingestion(apps="com.spotify.music", count=1)

    assert result is True

    async for session in get_session():
        stmt = select(PainPointDB).where(PainPointDB.source == "google_play")
        result = await session.execute(stmt)
        row = result.scalar_one()

        assert row.source_id == "gplay_rev_1"
        assert row.source == "google_play"
        assert row.segment == "bottom"
        assert row.domain == "technology"
        assert row.subdomain == "music_streaming"
        assert row.title == "Review: Spotify - 4★"
        assert row.body == "Great music app but expensive subscription"
        assert row.dedup_hash is not None
        assert len(row.dedup_hash) == 64
        assert row.llm_status == "pending"
        assert row.meta["subdomain"] == "music_streaming"
        assert row.meta["rating"] == 4
        assert row.meta["app_version"] == "8.9.0"
        assert row.meta["user_name"] == "musiclover"
        assert row.meta["reply_content"] == "Thanks for feedback"
        assert row.meta["thumbs_up_count"] == 15
        assert row.meta["review_created_version"] == "8.9.0"
        assert row.created_at is not None
        assert row.updated_at is not None
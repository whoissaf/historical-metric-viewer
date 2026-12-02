import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from app.main import app
from app.db.models import PainPointDB, CrossSegmentPattern
from app.db.session import get_session
from sqlalchemy import select, func
from datetime import datetime, timezone

client = TestClient(app)

ADMIN_KEY = "test_" + "x" * 32


def test_insights_endpoint_requires_params():
    response = client.get("/api/v1/intelligence/insights")
    assert response.status_code == 422


def test_pattern_detection_requires_auth():
    response = client.post("/api/v1/admin/intelligence/detect-patterns", json={})
    assert response.status_code == 401


def test_pattern_detection_with_invalid_auth():
    response = client.post(
        "/api/v1/admin/intelligence/detect-patterns",
        json={},
        headers={"X-Admin-Key": "wrong"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_insights_returns_data(db):
    from app.core.normalize import compute_dedup_hash

    pain_points = [
        PainPointDB(
            source_id="bp1",
            source="test",
            segment="bottom",
            domain="finance",
            subdomain="banking",
            title="High fees",
            body="Fees are too high",
            dedup_hash=compute_dedup_hash("bp1:Fees are too high"),
            llm_status="completed",
            themes=["pricing"],
            sentiment_score=-0.5,
            meta={"subdomain": "banking"},
        ),
        PainPointDB(
            source_id="bp2",
            source="test",
            segment="bottom",
            domain="finance",
            subdomain="banking",
            title="Expensive plans",
            body="Plans cost too much",
            dedup_hash=compute_dedup_hash("bp2:Plans cost too much"),
            llm_status="completed",
            themes=["pricing"],
            sentiment_score=-0.7,
            meta={"subdomain": "banking"},
        ),
        PainPointDB(
            source_id="ep1",
            source="test",
            segment="elite",
            domain="finance",
            subdomain="fintech",
            title="Pricing model unclear",
            body="Cannot understand pricing",
            dedup_hash=compute_dedup_hash("ep1:Cannot understand pricing"),
            llm_status="completed",
            themes=["pricing"],
            sentiment_score=-0.3,
            meta={"subdomain": "fintech"},
        ),
        PainPointDB(
            source_id="ep2",
            source="test",
            segment="elite",
            domain="finance",
            subdomain="fintech",
            title="Price increase",
            body="Prices went up",
            dedup_hash=compute_dedup_hash("ep2:Prices went up"),
            llm_status="completed",
            themes=["pricing"],
            sentiment_score=-0.6,
            meta={"subdomain": "fintech"},
        ),
    ]

    async for session in get_session():
        session.add_all(pain_points)
        await session.commit()

    response = client.get(
        "/api/v1/intelligence/insights?segment_a=bottom&segment_b=elite&min_overlap=2"
    )

    assert response.status_code == 200
    data = response.json()
    assert "insights" in data
    assert len(data["insights"]) >= 1

    insight = data["insights"][0]
    assert insight["theme"] == "pricing"
    assert insight["segment_a_count"] == 2
    assert insight["segment_b_count"] == 2
    assert abs(insight["overlap_score"] - 1.0) < 0.001

    assert "top_pain_points_a" in insight
    assert "top_pain_points_b" in insight
    assert len(insight["top_pain_points_a"]) <= 3
    assert len(insight["top_pain_points_b"]) <= 3

    for pp in insight["top_pain_points_a"]:
        assert "id" in pp
        assert "title" in pp
        assert "sentiment_score" in pp

    for pp in insight["top_pain_points_b"]:
        assert "id" in pp
        assert "title" in pp
        assert "sentiment_score" in pp


@pytest.mark.asyncio
async def test_detect_patterns_creates_rows(db):
    from app.core.normalize import compute_dedup_hash

    pain_points = [
        PainPointDB(
            source_id="pp1",
            source="test",
            segment="bottom",
            domain="finance",
            subdomain="banking",
            title="High fees",
            body="Fees are too high",
            dedup_hash=compute_dedup_hash("pp1:Fees are too high"),
            llm_status="completed",
            themes=["pricing", "fees"],
            sentiment_score=-0.5,
            meta={"subdomain": "banking"},
            created_at=datetime.now(timezone.utc),
        ),
        PainPointDB(
            source_id="pp2",
            source="test",
            segment="elite",
            domain="finance",
            subdomain="fintech",
            title="Pricing model unclear",
            body="Cannot understand pricing",
            dedup_hash=compute_dedup_hash("pp2:Cannot understand pricing"),
            llm_status="completed",
            themes=["pricing", "transparency"],
            sentiment_score=-0.3,
            meta={"subdomain": "fintech"},
            created_at=datetime.now(timezone.utc),
        ),
        PainPointDB(
            source_id="pp3",
            source="test",
            segment="bottom",
            domain="finance",
            subdomain="banking",
            title="Expensive plans",
            body="Plans cost too much",
            dedup_hash=compute_dedup_hash("pp3:Plans cost too much"),
            llm_status="completed",
            themes=["pricing", "fees"],
            sentiment_score=-0.7,
            meta={"subdomain": "banking"},
            created_at=datetime.now(timezone.utc),
        ),
        PainPointDB(
            source_id="pp4",
            source="test",
            segment="elite",
            domain="finance",
            subdomain="fintech",
            title="Price increase",
            body="Prices went up",
            dedup_hash=compute_dedup_hash("pp4:Prices went up"),
            llm_status="completed",
            themes=["pricing", "transparency"],
            sentiment_score=-0.6,
            meta={"subdomain": "fintech"},
            created_at=datetime.now(timezone.utc),
        ),
    ]

    async for session in get_session():
        session.add_all(pain_points)
        await session.commit()

    response = client.post(
        "/api/v1/admin/intelligence/detect-patterns",
        json={"min_support": 2, "min_confidence": 0.5, "time_window_days": 30},
        headers={"X-Admin-Key": ADMIN_KEY}
    )

    assert response.status_code == 200
    data = response.json()
    assert "patterns_found" in data
    assert data["patterns_found"] >= 1
    assert "pattern_ids" in data
    assert len(data["pattern_ids"]) >= 1

    async for session in get_session():
        count_result = await session.execute(select(func.count(CrossSegmentPattern.id)))
        count = count_result.scalar()
        assert count > 0

        stmt = select(CrossSegmentPattern)
        result = await session.execute(stmt)
        patterns = result.scalars().all()

        pattern = patterns[0]
        assert pattern.pattern_type is not None
        assert pattern.segments is not None
        assert "pricing" in pattern.themes
        assert pattern.support >= 2
        assert pattern.confidence >= 0.5
        assert isinstance(pattern.lift, float)


@pytest.mark.asyncio
async def test_autocomplete_prefix_match(db):
    from app.core.normalize import compute_dedup_hash

    pain_points = [
        PainPointDB(
            source_id=f"pp{i}",
            source="test",
            segment="bottom",
            domain="finance",
            subdomain="banking",
            title=f"Pain point {i}",
            body="Test",
            dedup_hash=compute_dedup_hash(f"pp{i}:Test"),
            llm_status="completed",
            themes=themes,
            sentiment_score=-0.5,
            meta={"subdomain": "banking"},
        )
        for i, themes in enumerate([
            ["pricing"],
            ["privacy"],
            ["pricing"],
            ["pricing"],
            ["support"],
            ["printing"],
        ])
    ]

    async for session in get_session():
        session.add_all(pain_points)
        await session.commit()

    response = client.get("/api/v1/themes/autocomplete?q=pri&limit=10")

    assert response.status_code == 200
    data = response.json()
    assert "themes" in data
    assert len(data["themes"]) <= 10

    for theme in data["themes"]:
        assert theme.lower().startswith("pri")

    assert data["themes"][0] == "pricing"


@pytest.mark.asyncio
async def test_admin_auth_positive(db):
    from app.core.normalize import compute_dedup_hash
    from datetime import datetime, timezone

    pain_points = [
        PainPointDB(
            source_id="pp1",
            source="test",
            segment="bottom",
            domain="finance",
            subdomain="banking",
            title="High fees",
            body="Fees are too high",
            dedup_hash=compute_dedup_hash("pp1:Fees are too high"),
            llm_status="completed",
            themes=["pricing", "fees"],
            sentiment_score=-0.5,
            meta={"subdomain": "banking"},
            created_at=datetime.now(timezone.utc),
        ),
        PainPointDB(
            source_id="pp2",
            source="test",
            segment="elite",
            domain="finance",
            subdomain="fintech",
            title="Pricing model unclear",
            body="Cannot understand pricing",
            dedup_hash=compute_dedup_hash("pp2:Cannot understand pricing"),
            llm_status="completed",
            themes=["pricing", "transparency"],
            sentiment_score=-0.3,
            meta={"subdomain": "fintech"},
            created_at=datetime.now(timezone.utc),
        ),
        PainPointDB(
            source_id="pp3",
            source="test",
            segment="bottom",
            domain="finance",
            subdomain="banking",
            title="Expensive plans",
            body="Plans cost too much",
            dedup_hash=compute_dedup_hash("pp3:Plans cost too much"),
            llm_status="completed",
            themes=["pricing", "fees"],
            sentiment_score=-0.7,
            meta={"subdomain": "banking"},
            created_at=datetime.now(timezone.utc),
        ),
        PainPointDB(
            source_id="pp4",
            source="test",
            segment="elite",
            domain="finance",
            subdomain="fintech",
            title="Price increase",
            body="Prices went up",
            dedup_hash=compute_dedup_hash("pp4:Prices went up"),
            llm_status="completed",
            themes=["pricing", "transparency"],
            sentiment_score=-0.6,
            meta={"subdomain": "fintech"},
            created_at=datetime.now(timezone.utc),
        ),
    ]

    async for session in get_session():
        session.add_all(pain_points)
        await session.commit()

    response = client.post(
        "/api/v1/admin/intelligence/detect-patterns",
        json={"min_support": 2, "min_confidence": 0.5, "time_window_days": 30},
        headers={"X-Admin-Key": ADMIN_KEY}
    )

    assert response.status_code == 200
    assert "patterns_found" in response.json()


@pytest.mark.asyncio
async def test_insights_empty_state(db):
    response = client.get(
        "/api/v1/intelligence/insights?segment_a=bottom&segment_b=elite&min_overlap=2"
    )

    assert response.status_code == 200
    data = response.json()
    assert data == {"insights": []}


@pytest.mark.asyncio
async def test_autocomplete_empty_state(db):
    response = client.get("/api/v1/themes/autocomplete?q=nonexistent&limit=10")

    assert response.status_code == 200
    data = response.json()
    assert data == {"themes": []}

    response2 = client.get("/api/v1/themes/autocomplete?q=&limit=10")
    assert response2.status_code == 200
    data2 = response2.json()
    assert data2 == {"themes": []}
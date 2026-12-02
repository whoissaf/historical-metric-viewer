import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.connectors.cfpb.mapper import map_complaint
from app.connectors.cfpb.client import CFPBClient, CFPBConfig
from app.schemas.pain_point import PainPoint
from app.db.models import PainPointDB
from app.db.session import get_session
from sqlalchemy import select, func


def test_map_complaint_basic():
    sample = {
        "_source": {
            "complaint_id": "123456",
            "product": "Credit card",
            "complaint_what_happened": "I was charged a fee I didn't agree to.",
            "issue": "Billing disputes",
            "sub_issue": "Fee dispute",
            "company": "Big Bank",
            "state": "CA",
            "zip_code": "90001",
            "submitted_via": "Web",
            "date_received": "2024-01-15",
            "date_sent_to_company": "2024-01-16",
            "company_response": "Closed with explanation",
            "timely": "Yes",
            "consumer_disputed": "No",
            "sub_product": "General purpose credit card"
        }
    }
    
    pp = map_complaint(sample)
    
    assert isinstance(pp, PainPoint)
    assert pp.source_id == "123456"
    assert pp.source == "cfpb"
    assert pp.segment == "bottom"
    assert pp.domain == "finance"
    assert pp.subdomain == "banking"
    assert "fee" in pp.body.lower()
    assert pp.dedup_hash is not None
    assert len(pp.dedup_hash) == 64
    assert pp.llm_status == "pending"
    assert pp.metadata["subdomain"] == "banking"
    assert pp.metadata["product"] == "Credit card"


def test_map_complaint_missing_fields():
    sample = {
        "_source": {
            "complaint_id": "789012",
            "product": "Credit reporting",
            "complaint_what_happened": "Wrong info on my report.",
        }
    }
    
    pp = map_complaint(sample)
    
    assert pp.source_id == "789012"
    assert pp.segment == "bottom"
    assert pp.domain == "finance"
    assert pp.subdomain == "credit_reporting"
    assert pp.llm_status == "pending"


def test_map_complaint_deterministic_hash():
    sample = {
        "_source": {
            "complaint_id": "123",
            "product": "Bank account or service",
            "complaint_what_happened": "Test complaint",
        }
    }
    
    pp1 = map_complaint(sample)
    pp2 = map_complaint(sample)
    
    assert pp1.dedup_hash == pp2.dedup_hash


def test_map_complaint_all_subdomains():
    products_and_subdomains = [
        ("Bank account or service", "banking"),
        ("Credit card", "banking"),
        ("Money transfer", "banking"),
        ("Credit reporting", "credit_reporting"),
        ("Consumer Loan", "lending"),
        ("Payday loan", "lending"),
        ("Mortgage", "lending"),
    ]
    
    for product, expected_subdomain in products_and_subdomains:
        sample = {
            "_source": {
                "complaint_id": f"id_{product}",
                "product": product,
                "complaint_what_happened": "Test",
            }
        }
        pp = map_complaint(sample)
        assert pp.subdomain == expected_subdomain, f"Failed for {product}: got {pp.subdomain}, expected {expected_subdomain}"


SAMPLE_CFPB_RESPONSE = [
    {
        "_source": {
            "complaint_id": "COMP-123456",
            "product": "Credit card",
            "complaint_what_happened": "I was charged a fee I didn't agree to.",
            "issue": "Billing disputes",
            "sub_issue": "Fee dispute",
            "company": "Big Bank",
            "state": "CA",
            "zip_code": "90001",
            "submitted_via": "Web",
            "date_received": "2024-01-15",
            "date_sent_to_company": "2024-01-16",
            "company_response": "Closed with explanation",
            "timely": "Yes",
            "consumer_disputed": "No",
            "sub_product": "General purpose credit card"
        }
    },
    {
        "_source": {
            "complaint_id": "COMP-789012",
            "product": "Mortgage",
            "complaint_what_happened": "My mortgage servicer lost my payment.",
            "issue": "Payment processing",
            "sub_issue": "Lost payment",
            "company": "Mortgage Co",
            "state": "NY",
            "zip_code": "10001",
            "submitted_via": "Phone",
            "date_received": "2024-01-15",
            "date_sent_to_company": "2024-01-17",
            "company_response": "In progress",
            "timely": "No",
            "consumer_disputed": "Yes",
            "sub_product": "Fixed-rate mortgage"
        }
    }
]

SAMPLE_CFPB_SINGLE = [
    {
        "_source": {
            "complaint_id": "COMP-999999",
            "product": "Bank account or service",
            "complaint_what_happened": "Unauthorized transaction on my account.",
            "issue": "Fraud",
            "sub_issue": "Unauthorized transaction",
            "company": "Test Bank",
            "state": "TX",
            "zip_code": "75001",
            "submitted_via": "Web",
            "date_received": "2024-01-10",
            "date_sent_to_company": "2024-01-11",
            "company_response": "Closed with monetary relief",
            "timely": "Yes",
            "consumer_disputed": "No",
            "sub_product": "Checking account"
        }
    }
]


@pytest.mark.asyncio
async def test_ingestion_end_to_end(db, monkeypatch):
    from scripts.run_cfpb import run_cfpb_ingestion
    
    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_CFPB_RESPONSE)
    mock_client.close = AsyncMock()
    
    monkeypatch.setattr("scripts.run_cfpb.CFPBClient", lambda *a, **kw: mock_client)
    
    result = await run_cfpb_ingestion(since="2024-01-01", until="2024-01-02")
    
    assert result is True
    
    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count = count_result.scalar()
        assert count == 2
        
        stmt = select(PainPointDB).where(PainPointDB.source == "cfpb")
        result = await session.execute(stmt)
        rows = result.scalars().all()
        
        assert len(rows) == 2
        for row in rows:
            assert row.segment == "bottom"
            assert row.domain == "finance"
            assert row.subdomain in ("banking", "lending")
            assert row.llm_status == "pending"
            assert row.source == "cfpb"
            assert row.source_id in ("COMP-123456", "COMP-789012")
            assert row.dedup_hash is not None
            assert len(row.dedup_hash) == 64


@pytest.mark.asyncio
async def test_ingestion_idempotent(db, monkeypatch):
    from scripts.run_cfpb import run_cfpb_ingestion
    
    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_CFPB_RESPONSE)
    mock_client.close = AsyncMock()
    
    monkeypatch.setattr("scripts.run_cfpb.CFPBClient", lambda *a, **kw: mock_client)
    
    result1 = await run_cfpb_ingestion(since="2024-01-01", until="2024-01-02")
    assert result1 is True
    
    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count1 = count_result.scalar()
        assert count1 == 2
    
    result2 = await run_cfpb_ingestion(since="2024-01-01", until="2024-01-02")
    assert result2 is True
    
    async for session in get_session():
        count_result = await session.execute(select(func.count(PainPointDB.id)))
        count2 = count_result.scalar()
        assert count2 == 2


@pytest.mark.asyncio
async def test_rate_limiter_retry_after(monkeypatch):
    import asyncio
    
    mock_responses = [
        MagicMock(status_code=429, headers={"Retry-After": "2"}, raise_for_status=MagicMock(side_effect=Exception("429"))),
        MagicMock(status_code=200, json=MagicMock(return_value={"hits": {"hits": SAMPLE_CFPB_SINGLE}}), raise_for_status=MagicMock())
    ]
    
    mock_httpx_client = AsyncMock()
    mock_httpx_client.get.side_effect = mock_responses
    mock_httpx_client.aclose = AsyncMock()
    
    def mock_init(self, config=None):
        self.config = config or CFPBConfig()
        self.client = mock_httpx_client
    
    monkeypatch.setattr(CFPBClient, "__init__", mock_init)
    
    sleep_calls = []
    async def capture_sleep(delay):
        sleep_calls.append(delay)
    monkeypatch.setattr(asyncio, "sleep", capture_sleep)
    
    client = CFPBClient()
    client.config.max_retries = 3
    
    result = await client.fetch_complaints("2024-01-01", "2024-01-02")
    
    assert result == {"hits": {"hits": SAMPLE_CFPB_SINGLE}}
    assert sleep_calls == [2]


@pytest.mark.asyncio
async def test_rate_limiter_exponential_backoff(monkeypatch):
    import asyncio
    import httpx
    
    def make_500_error():
        request = MagicMock()
        response = MagicMock(status_code=500)
        return httpx.HTTPStatusError("500 Server Error", request=request, response=response)
    
    mock_responses = [
        MagicMock(status_code=500, raise_for_status=MagicMock(side_effect=make_500_error())),
        MagicMock(status_code=500, raise_for_status=MagicMock(side_effect=make_500_error())),
        MagicMock(status_code=500, raise_for_status=MagicMock(side_effect=make_500_error())),
        MagicMock(status_code=200, json=MagicMock(return_value={"hits": {"hits": SAMPLE_CFPB_SINGLE}}), raise_for_status=MagicMock())
    ]
    
    mock_httpx_client = AsyncMock()
    mock_httpx_client.get.side_effect = mock_responses
    mock_httpx_client.aclose = AsyncMock()
    
    def mock_init(self, config=None):
        self.config = config or CFPBConfig()
        self.client = mock_httpx_client
    
    monkeypatch.setattr(CFPBClient, "__init__", mock_init)
    
    sleep_calls = []
    async def capture_sleep(delay):
        sleep_calls.append(delay)
    monkeypatch.setattr(asyncio, "sleep", capture_sleep)
    
    client = CFPBClient()
    client.config.max_retries = 4
    
    result = await client.fetch_complaints("2024-01-01", "2024-01-02")
    
    assert result == {"hits": {"hits": SAMPLE_CFPB_SINGLE}}
    assert sleep_calls == [1, 2, 4]


@pytest.mark.asyncio
async def test_ingestion_integration_real_db(db, monkeypatch):
    from scripts.run_cfpb import run_cfpb_ingestion
    
    mock_client = AsyncMock()
    mock_client.fetch_all = AsyncMock(return_value=SAMPLE_CFPB_SINGLE)
    mock_client.close = AsyncMock()
    
    monkeypatch.setattr("scripts.run_cfpb.CFPBClient", lambda *a, **kw: mock_client)
    
    result = await run_cfpb_ingestion(since="2024-01-01", until="2024-01-02")
    
    assert result is True
    
    async for session in get_session():
        stmt = select(PainPointDB).where(PainPointDB.source == "cfpb")
        result = await session.execute(stmt)
        row = result.scalar_one()
        
        assert row.source_id == "COMP-999999"
        assert row.source == "cfpb"
        assert row.segment == "bottom"
        assert row.domain == "finance"
        assert row.subdomain == "banking"
        assert row.title == "Bank account or service"
        assert "Unauthorized transaction" in row.body
        assert "Issue: Fraud" in row.body
        assert "Sub-issue: Unauthorized transaction" in row.body
        assert row.dedup_hash is not None
        assert len(row.dedup_hash) == 64
        assert row.llm_status == "pending"
        assert row.meta["subdomain"] == "banking"
        assert row.meta["product"] == "Bank account or service"
        assert row.meta["issue"] == "Fraud"
        assert row.meta["sub_issue"] == "Unauthorized transaction"
        assert row.meta["sub_product"] == "Checking account"
        assert row.meta["company"] == "Test Bank"
        assert row.meta["state"] == "TX"
        assert row.meta["zip_code"] == "75001"
        assert row.meta["submitted_via"] == "Web"
        assert row.meta["date_received"] == "2024-01-10"
        assert row.meta["date_sent_to_company"] == "2024-01-11"
        assert row.meta["company_response"] == "Closed with monetary relief"
        assert row.meta["timely"] == "Yes"
        assert row.meta["consumer_disputed"] == "No"
        assert row.created_at is not None
        assert row.updated_at is not None
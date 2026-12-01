import pytest
from app.core.normalize import compute_dedup_hash
from app.schemas.pain_point import PainPoint

def test_compute_dedup_hash_html_strip():
    assert compute_dedup_hash("<p>Hello</p>  world") == compute_dedup_hash("Hello world")

def test_compute_dedup_hash_whitespace_collapse():
    assert compute_dedup_hash("Hello    world") == compute_dedup_hash("Hello world")

def test_compute_dedup_hash_unicode_nfc():
    assert compute_dedup_hash("café") == compute_dedup_hash("cafe\u0301")

def test_compute_dedup_hash_empty_string():
    result = compute_dedup_hash("")
    assert len(result) == 64  # SHA-256 hex string
    assert result == compute_dedup_hash("")

def test_compute_dedup_hash_all_whitespace():
    result = compute_dedup_hash("   \n\t  ")
    assert len(result) == 64
    assert result == compute_dedup_hash("   \n\t  ")

def test_pain_point_model_validation():
    pp = PainPoint(
        source_id="test123",
        source="cfpb",
        segment="bottom",
        domain="finance",
        title="Test complaint",
        body="This is a test",
        dedup_hash="a" * 64,
    )
    assert pp.llm_status == "pending"
    assert pp.subdomain is None
    assert pp.metadata == {}

def test_pain_point_with_subdomain():
    pp = PainPoint(
        source_id="test123",
        source="cfpb",
        segment="bottom",
        domain="finance",
        subdomain="banking",
        title="Test complaint",
        body="This is a test",
        dedup_hash="a" * 64,
        metadata={"subdomain": "banking", "extra": "value"}
    )
    assert pp.subdomain == "banking"
    assert pp.metadata["subdomain"] == "banking"
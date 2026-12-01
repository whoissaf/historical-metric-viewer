import pytest
from app.connectors.cfpb.mapper import map_complaint
from app.schemas.pain_point import PainPoint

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
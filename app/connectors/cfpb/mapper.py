from app.schemas.pain_point import PainPoint
from app.core.normalize import compute_dedup_hash
from typing import Optional

PRODUCT_TO_SUBDOMAIN = {
    "Bank account or service": "banking",
    "Credit card": "banking",
    "Money transfer": "banking",
    "Credit reporting": "credit_reporting",
    "Consumer Loan": "lending",
    "Payday loan": "lending",
    "Mortgage": "lending",
}

def map_complaint(complaint: dict) -> PainPoint:
    source = complaint.get("_source", {})
    complaint_id = source.get("complaint_id", "")
    
    title = source.get("product", "CFPB Complaint")
    body = source.get("complaint_what_happened", "")
    if source.get("issue"):
        body = f"{body}\n\nIssue: {source['issue']}".strip()
    if source.get("sub_issue"):
        body = f"{body}\n\nSub-issue: {source['sub_issue']}".strip()
    
    product = source.get("product", "")
    subdomain = PRODUCT_TO_SUBDOMAIN.get(product, "other")
    
    dedup_hash = compute_dedup_hash(f"{complaint_id}:{title}:{body}")
    
    return PainPoint(
        source_id=complaint_id,
        source="cfpb",
        segment="bottom",
        domain="finance",
        subdomain=subdomain,
        title=title,
        body=body,
        dedup_hash=dedup_hash,
        metadata={
            "subdomain": subdomain,
            "product": product,
            "issue": source.get("issue"),
            "sub_issue": source.get("sub_issue"),
            "sub_product": source.get("sub_product"),
            "company": source.get("company"),
            "state": source.get("state"),
            "zip_code": source.get("zip_code"),
            "submitted_via": source.get("submitted_via"),
            "date_received": source.get("date_received"),
            "date_sent_to_company": source.get("date_sent_to_company"),
            "company_response": source.get("company_response"),
            "timely": source.get("timely"),
            "consumer_disputed": source.get("consumer_disputed"),
        }
    )
from app.schemas.pain_point import PainPoint
from app.core.normalize import compute_dedup_hash
from app.connectors.google_play.categories import get_app_category

def map_review(review: dict, app_id: str) -> PainPoint:
    review_id = review.get("reviewId", "")
    content = review.get("content", "")
    score = review.get("score", 0)
    user_name = review.get("userName", "Anonymous")
    app_version = review.get("appVersion", "")
    reply_content = review.get("replyContent")
    
    category = get_app_category(app_id)
    
    title = f"Review: {category['app_name']} - {score}★"
    body = content
    
    dedup_hash = compute_dedup_hash(f"{review_id}:{content}")
    
    metadata = {
        "subdomain": category["subdomain"],
        "rating": score,
        "app_version": app_version,
        "user_name": user_name,
        "reply_content": reply_content,
        "thumbs_up_count": review.get("thumbsUpCount", 0),
        "review_created_version": review.get("reviewCreatedVersion", ""),
    }
    
    return PainPoint(
        source_id=review_id,
        source="google_play",
        segment=category["segment"],
        domain=category["domain"],
        subdomain=category["subdomain"],
        title=title,
        body=body,
        dedup_hash=dedup_hash,
        metadata=metadata
    )
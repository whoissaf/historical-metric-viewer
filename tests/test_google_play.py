import pytest
from app.connectors.google_play.mapper import map_review
from app.connectors.google_play.categories import get_app_category, APP_CATEGORIES
from app.schemas.pain_point import PainPoint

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
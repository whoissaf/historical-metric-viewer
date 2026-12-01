import pytest
from app.connectors.hn_algolia.mapper import map_hit, determine_subdomain
from app.schemas.pain_point import PainPoint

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
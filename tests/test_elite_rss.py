import pytest
from app.connectors.elite_rss.mapper import map_entry, strip_html
from app.connectors.elite_rss.feeds import FEEDS
from app.schemas.pain_point import PainPoint

def test_strip_html():
    assert strip_html("<p>Hello</p>") == "Hello"
    assert strip_html("<div>Test</div>") == "Test"
    assert strip_html("No HTML") == "No HTML"
    assert strip_html("") == ""

def test_map_entry_hn():
    feed_config = FEEDS[0]  # HN
    entry = {
        "link": "https://news.ycombinator.com/item?id=123",
        "title": "HN Post",
        "summary": "<p>This is a summary</p>",
        "author": "user123",
        "published": "2024-01-01T00:00:00Z",
        "_feed_config": feed_config,
    }
    
    pp = map_entry(entry, feed_config)
    
    assert isinstance(pp, PainPoint)
    assert pp.source_id == "https://news.ycombinator.com/item?id=123"
    assert pp.source == "elite_rss"
    assert pp.segment == "elite"
    assert pp.domain == "technology"
    assert pp.subdomain == "hacker_news"
    assert pp.title == "HN Post"
    assert pp.body == "This is a summary"
    assert pp.metadata["subdomain"] == "hacker_news"

def test_map_entry_verge():
    feed_config = FEEDS[1]  # The Verge
    entry = {
        "link": "https://theverge.com/article",
        "title": "Verge Article",
        "description": "Description here",
        "author": "author1",
        "_feed_config": feed_config,
    }
    
    pp = map_entry(entry, feed_config)
    
    assert pp.subdomain == "consumer_tech"

def test_map_entry_missing_summary():
    feed_config = FEEDS[0]
    entry = {
        "link": "https://example.com",
        "title": "No Summary",
        "content": [{"value": "<p>Content value</p>"}],
        "_feed_config": feed_config,
    }
    
    pp = map_entry(entry, feed_config)
    
    assert pp.body == "Content value"

def test_map_entry_fallback():
    feed_config = FEEDS[0]
    entry = {
        "id": "fallback-id",
        "title": "Fallback",
        "_feed_config": feed_config,
    }
    
    pp = map_entry(entry, feed_config)
    
    assert pp.source_id == "fallback-id"
    assert pp.body == ""

def test_map_entry_deterministic_hash():
    feed_config = FEEDS[0]
    entry = {
        "link": "https://example.com",
        "title": "Test",
        "summary": "Test body",
        "_feed_config": feed_config,
    }
    
    pp1 = map_entry(entry, feed_config)
    pp2 = map_entry(entry, feed_config)
    
    assert pp1.dedup_hash == pp2.dedup_hash
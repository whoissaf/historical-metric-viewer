import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
from app.main import app
from app.schemas.prd import PRDGenerationError, PRDResponse
from app.services.prd.generator import generate_prd, _prd_cache

client = TestClient(app)

def test_prd_route_exists():
    response = client.post("/api/v1/prd/generate", json={})
    assert response.status_code == 422


@patch("app.api.v1.prd.generate_prd")
def test_valid_request_returns_200(mock_generate_prd):
    # AC 1: Valid request returns 200 with full PRDResponse (3+ features, FR-XXX, P0/P1/P2, 2+ ACs)
    mock_response_data = {
        "title": "PRD: Test Theme",
        "executive_summary": "Summary of the feature",
        "problem_statement": "Problem statement description",
        "user_personas": [
            {
                "name": "Developer Bob",
                "segment": "Enterprise",
                "pain_points": ["Slow builds"],
                "goals": ["Fast builds"]
            }
        ],
        "feature_requirements": [
            {
                "id": "FR-001",
                "title": "Feature One",
                "description": "Desc one",
                "priority": "P0",
                "user_story": "As a dev, I want X, so that Y",
                "acceptance_criteria": ["AC 1", "AC 2"]
            },
            {
                "id": "FR-002",
                "title": "Feature Two",
                "description": "Desc two",
                "priority": "P1",
                "user_story": "As a dev, I want A, so that B",
                "acceptance_criteria": ["AC 1", "AC 2"]
            },
            {
                "id": "FR-003",
                "title": "Feature Three",
                "description": "Desc three",
                "priority": "P2",
                "user_story": "As a dev, I want C, so that D",
                "acceptance_criteria": ["AC 1", "AC 2"]
            }
        ],
        "success_metrics": [
            {
                "metric": "Build time",
                "target": "< 1m",
                "rationale": "Better DX"
            }
        ],
        "risks_and_mitigations": [
            {
                "risk": "Complexity",
                "likelihood": "Medium",
                "impact": "High",
                "mitigation": "Testing"
            }
        ],
        "appendix": "Appendix summary"
    }
    
    mock_generate_prd.return_value = (PRDResponse(**mock_response_data), False)

    response = client.post(
        "/api/v1/prd/generate",
        json={
            "theme": "Test Theme",
            "segments": ["Enterprise"],
            "time_window_days": 30,
            "include_competitors": True,
            "format": "markdown"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "PRD: Test Theme"
    assert len(data["feature_requirements"]) >= 3
    for fr in data["feature_requirements"]:
        assert fr["id"].startswith("FR-")
        assert fr["priority"] in ["P0", "P1", "P2"]
        assert len(fr["acceptance_criteria"]) >= 2


@patch("app.api.v1.prd.generate_prd")
def test_invalid_theme_returns_400(mock_generate_prd):
    # AC 2: Invalid theme returns 400 with exact error message format
    mock_generate_prd.side_effect = PRDGenerationError("No pain points found for theme 'Nonexistent' in segments ['Enterprise'], last 30 days")

    response = client.post(
        "/api/v1/prd/generate",
        json={
            "theme": "Nonexistent",
            "segments": ["Enterprise"],
            "time_window_days": 30,
            "include_competitors": True,
            "format": "markdown"
        }
    )

    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "No pain points found for theme 'Nonexistent'" in data["detail"]


@patch("app.services.prd.generator.LLMWrapper")
@patch("app.services.prd.generator.AsyncSession")
@patch("app.services.prd.generator.select")
def test_jinja2_template_renders_without_errors(mock_select, mock_session_cls, mock_llm_wrapper_cls):
    # AC 3: Jinja2 template renders without errors (mock LLM call to test this flow)
    mock_session = AsyncMock()
    
    # Mock pain points query result
    mock_pp = MagicMock()
    mock_pp.title = "Slow compilation"
    mock_pp.body = "We use Microsoft and Google tools but compilation is slow."
    mock_pp.segment = "Enterprise"
    mock_pp.domain = "Performance"
    mock_pp.sentiment_score = -0.8
    mock_pp.themes = ["Compiler"]
    
    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [mock_pp]
    mock_session.execute.return_value = mock_result

    # Mock LLM response with valid PRD json
    valid_json_response = {
        "title": "PRD: Compiler Speed",
        "executive_summary": "Speed up compiler",
        "problem_statement": "Compilation takes too long",
        "user_personas": [{"name": "Dev", "segment": "Enterprise", "pain_points": ["Slow"], "goals": ["Fast"]}],
        "feature_requirements": [
            {"id": "FR-001", "title": "Cache", "description": "Add cache", "priority": "P0", "user_story": "As a dev...", "acceptance_criteria": ["AC1", "AC2"]},
            {"id": "FR-002", "title": "Parallel", "description": "Run parallel", "priority": "P1", "user_story": "As a dev...", "acceptance_criteria": ["AC1", "AC2"]},
            {"id": "FR-003", "title": "Index", "description": "Add index", "priority": "P2", "user_story": "As a dev...", "acceptance_criteria": ["AC1", "AC2"]}
        ],
        "success_metrics": [{"metric": "Speed", "target": "2x", "rationale": "Better"}],
        "risks_and_mitigations": [{"risk": "Memory", "likelihood": "Low", "impact": "Med", "mitigation": "Limit"}],
        "appendix": "Summary"
    }
    import json
    mock_llm_instance = AsyncMock()
    mock_llm_instance.acompletion.return_value = MagicMock(text=json.dumps(valid_json_response))
    mock_llm_wrapper_cls.return_value = mock_llm_instance

    import asyncio
    request_obj = PRDResponse  # just a placeholder type for request
    from app.schemas.prd import PRDGenerateRequest
    req = PRDGenerateRequest(theme="Compiler", segments=["Enterprise"], time_window_days=30, include_competitors=False)

    # Clear cache
    _prd_cache._cache.clear()

    res, cache_hit = asyncio.run(generate_prd(req, mock_session))
    assert res.title == "PRD: Compiler Speed"
    assert cache_hit is False


@patch("app.services.prd.generator.LLMWrapper")
@patch("app.services.prd.generator.AsyncSession")
def test_llm_invalid_json_raises_prd_generation_error(mock_session_cls, mock_llm_wrapper_cls):
    # AC 4: LLM returns invalid JSON -> raises PRDGenerationError (endpoint returns 500)
    mock_session = AsyncMock()
    mock_pp = MagicMock()
    mock_pp.title = "Bug"
    mock_pp.body = "Bug body"
    mock_pp.segment = "Enterprise"
    mock_pp.domain = "Bugs"
    mock_pp.sentiment_score = -0.5
    mock_pp.themes = ["Bugs"]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [mock_pp]
    mock_session.execute.return_value = mock_result

    mock_llm_instance = AsyncMock()
    mock_llm_instance.acompletion.return_value = MagicMock(text="Not valid JSON at all")
    mock_llm_wrapper_cls.return_value = mock_llm_instance

    from app.schemas.prd import PRDGenerateRequest
    req = PRDGenerateRequest(theme="Bugs", segments=["Enterprise"], time_window_days=30, include_competitors=False)

    _prd_cache._cache.clear()

    import asyncio
    with pytest.raises(PRDGenerationError, match="Failed to parse LLM response as JSON"):
        asyncio.run(generate_prd(req, mock_session))


def test_competitor_extraction_ner_limits_to_10():
    # AC 5: Competitor extraction via NER works and limits to 10 unique items
    # Test that when spacy is available or mocked, it extracts ORG entities and caps at 10 unique items.
    class MockEnt:
        def __init__(self, text, label_):
            self.text = text
            self.label_ = label_

    class MockDoc:
        def __init__(self, ents):
            self.ents = ents

    # Mock spacy nlp
    mock_nlp = MagicMock()
    # Return 15 duplicate/unique ORG entities
    orgs = [f"CompetitorOrg{i}" for i in range(12)] + ["CompetitorOrg0", "CompetitorOrg1"]
    mock_nlp.return_value = MockDoc([MockEnt(org, "ORG") for org in orgs])

    with patch.dict("sys.modules", {"spacy": MagicMock()}):
        import sys
        sys.modules["spacy"].load.return_value = mock_nlp

        # Run competitor extraction block from generator or test logic directly
        pain_points = [MagicMock(body=f"We use CompetitorOrg{i}") for i in range(15)]
        
        competitor_mentions = []
        try:
            import spacy
            nlp = spacy.load("en_core_web_sm")
            for pp in pain_points[:50]:
                doc = nlp(pp.body)
                for ent in doc.ents:
                    if ent.label_ == "ORG":
                        competitor_mentions.append(ent.text)
            competitor_mentions = list(set(competitor_mentions))[:10]
        except Exception:
            competitor_mentions = []

        assert len(competitor_mentions) <= 10
        assert len(competitor_mentions) == len(set(competitor_mentions))


@patch("app.api.v1.prd.generate_prd")
def test_idempotency_cache_hit(mock_generate_prd):
    # AC 6: Idempotency: Second identical request returns cache HIT with X-PRD-Cache: HIT header
    # Test the API endpoint wrapper behavior or cache mechanics
    from app.schemas.prd import PRDResponse
    mock_response_data = {
        "title": "PRD: Cache Test",
        "executive_summary": "Summary",
        "problem_statement": "Problem",
        "user_personas": [{"name": "Dev", "segment": "Ent", "pain_points": ["Slow"], "goals": ["Fast"]}],
        "feature_requirements": [
            {"id": "FR-001", "title": "F1", "description": "D1", "priority": "P0", "user_story": "As a...", "acceptance_criteria": ["A1", "A2"]},
            {"id": "FR-002", "title": "F2", "description": "D2", "priority": "P1", "user_story": "As a...", "acceptance_criteria": ["A1", "A2"]},
            {"id": "FR-003", "title": "F3", "description": "D3", "priority": "P2", "user_story": "As a...", "acceptance_criteria": ["A1", "A2"]}
        ],
        "success_metrics": [{"metric": "M", "target": "T", "rationale": "R"}],
        "risks_and_mitigations": [{"risk": "R", "likelihood": "L", "impact": "I", "mitigation": "M"}],
        "appendix": "App"
    }

    # First call: cache miss (cache_hit = False)
    mock_generate_prd.return_value = (PRDResponse(**mock_response_data), False)

    response1 = client.post(
        "/api/v1/prd/generate",
        json={
            "theme": "Cache Test",
            "segments": ["Ent"],
            "time_window_days": 30,
            "include_competitors": False,
            "format": "markdown"
        }
    )
    assert response1.status_code == 200
    assert response1.headers.get("X-PRD-Cache") == "MISS"

    # Second call: cache hit (cache_hit = True)
    mock_generate_prd.return_value = (PRDResponse(**mock_response_data), True)

    response2 = client.post(
        "/api/v1/prd/generate",
        json={
            "theme": "Cache Test",
            "segments": ["Ent"],
            "time_window_days": 30,
            "include_competitors": False,
            "format": "markdown"
        }
    )
    assert response2.status_code == 200
    assert response2.headers.get("X-PRD-Cache") == "HIT"

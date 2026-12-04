import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.prd import PRDGenerationError, PRDResponse, PRDGenerateRequest
from app.services.prd.generator import generate_prd, _prd_cache

client = TestClient(app)

@pytest.fixture
def valid_prd_data():
    return {
        "title": "PRD: Test Theme",
        "executive_summary": "Summary of the feature",
        "problem_statement": "Problem statement description",
        "user_personas": [
            {"name": "Developer Bob", "segment": "Enterprise", "pain_points": ["Slow builds"], "goals": ["Fast builds"]}
        ],
        "feature_requirements": [
            {"id": "FR-001", "title": "Feature One", "description": "Desc one", "priority": "P0", "user_story": "As a dev, I want X, so that Y", "acceptance_criteria": ["AC 1", "AC 2"]},
            {"id": "FR-002", "title": "Feature Two", "description": "Desc two", "priority": "P1", "user_story": "As a dev, I want A, so that B", "acceptance_criteria": ["AC 1", "AC 2"]},
            {"id": "FR-003", "title": "Feature Three", "description": "Desc three", "priority": "P2", "user_story": "As a dev, I want C, so that D", "acceptance_criteria": ["AC 1", "AC 2"]}
        ],
        "success_metrics": [{"metric": "Build time", "target": "< 1m", "rationale": "Better DX"}],
        "risks_and_mitigations": [{"risk": "Complexity", "likelihood": "Medium", "impact": "High", "mitigation": "Testing"}],
        "appendix": "Appendix summary"
    }

@pytest.fixture
def mock_session():
    session = AsyncMock()
    mock_pp = MagicMock()
    mock_pp.title = "Slow compilation"
    mock_pp.body = "We use Microsoft and Google tools but compilation is slow."
    mock_pp.segment = "Enterprise"
    mock_pp.domain = "Performance"
    mock_pp.sentiment_score = -0.8
    mock_pp.themes = ["Compiler"]
    
    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [mock_pp]
    session.execute.return_value = mock_result
    return session

def test_prd_route_exists():
    response = client.post("/api/v1/prd/generate", json={})
    assert response.status_code == 422

@patch("app.api.v1.prd.generate_prd")
def test_valid_request_returns_200(mock_generate_prd, valid_prd_data):
    mock_generate_prd.return_value = (PRDResponse(**valid_prd_data), False)
    response = client.post("/api/v1/prd/generate", json={"theme": "Test Theme", "segments": ["Enterprise"], "time_window_days": 30, "include_competitors": True, "format": "markdown"})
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
    mock_generate_prd.side_effect = PRDGenerationError("No pain points found for theme 'Nonexistent' in segments ['Enterprise'], last 30 days")
    response = client.post("/api/v1/prd/generate", json={"theme": "Nonexistent", "segments": ["Enterprise"], "time_window_days": 30, "include_competitors": True, "format": "markdown"})
    assert response.status_code == 400
    assert "No pain points found for theme 'Nonexistent'" in response.json()["detail"]

@pytest.mark.asyncio
@patch("app.services.prd.generator.LLMWrapper")
async def test_jinja2_template_renders_without_errors(mock_llm_wrapper_cls, mock_session, valid_prd_data):
    # AC 3: Jinja2 template renders without errors and passes correct context to LLM
    _prd_cache._cache.clear()
    
    mock_llm_instance = AsyncMock()
    mock_llm_instance.acompletion.return_value = MagicMock(text=json.dumps(valid_prd_data))
    mock_llm_wrapper_cls.return_value = mock_llm_instance

    # Mock patterns query (2nd call) to return empty list, preventing MagicMock leak into prompt
    mock_patterns_result = MagicMock()
    mock_patterns_result.scalars().all.return_value = []
    mock_session.execute.side_effect = [mock_session.execute.return_value, mock_patterns_result]

    req = PRDGenerateRequest(theme="Compiler", segments=["Enterprise"], time_window_days=30, include_competitors=False)
    
    res, cache_hit = await generate_prd(req, mock_session)
    
    assert res.title == "PRD: Test Theme"
    assert cache_hit is False
    
    # Verify the prompt passed to LLM contains expected context
    call_args = mock_llm_instance.acompletion.call_args
    prompt_messages = call_args[0][0]
    user_prompt = prompt_messages[1]["content"]
    assert "Compiler" in user_prompt
    assert "Slow compilation" in user_prompt
    assert "**Total pain points analyzed:** 1" in user_prompt

@pytest.mark.asyncio
@patch("app.services.prd.generator.LLMWrapper")
async def test_llm_invalid_json_raises_prd_generation_error(mock_llm_wrapper_cls, mock_session):
    # AC 4: LLM returns invalid JSON -> raises PRDGenerationError
    _prd_cache._cache.clear()
    
    mock_llm_instance = AsyncMock()
    mock_llm_instance.acompletion.return_value = MagicMock(text="Not valid JSON at all")
    mock_llm_wrapper_cls.return_value = mock_llm_instance

    req = PRDGenerateRequest(theme="Compiler", segments=["Enterprise"], time_window_days=30, include_competitors=False)
    
    with pytest.raises(PRDGenerationError, match="Failed to parse LLM response as JSON"):
        await generate_prd(req, mock_session)

@pytest.mark.asyncio
@patch("app.services.prd.generator.LLMWrapper")
async def test_competitor_extraction_ner_limits_to_10(mock_llm_wrapper_cls, mock_session, valid_prd_data):
    # AC 5: Competitor extraction via NER works, deduplicates, and limits to 10 unique items.
    # We actually call generate_prd and verify the prompt contains the competitors.
    _prd_cache._cache.clear()
    
    # Mock spacy module and its load function
    mock_spacy_module = MagicMock()
    class MockEnt:
        def __init__(self, text, label_):
            self.text = text
            self.label_ = label_
    class MockDoc:
        def __init__(self, ents):
            self.ents = ents
            
    orgs = [f"CompetitorOrg{i}" for i in range(12)] + ["CompetitorOrg0", "CompetitorOrg1"]
    mock_nlp = MagicMock()
    mock_nlp.return_value = MockDoc([MockEnt(org, "ORG") for org in orgs])
    mock_spacy_module.load.return_value = mock_nlp

    with patch.dict("sys.modules", {"spacy": mock_spacy_module}):
        mock_llm_instance = AsyncMock()
        mock_llm_instance.acompletion.return_value = MagicMock(text=json.dumps(valid_prd_data))
        mock_llm_wrapper_cls.return_value = mock_llm_instance

        req = PRDGenerateRequest(theme="Compiler", segments=["Enterprise"], time_window_days=30, include_competitors=True)
        res, cache_hit = await generate_prd(req, mock_session)
        
        # Verify the prompt passed to LLM contains competitor mentions
        call_args = mock_llm_instance.acompletion.call_args
        user_prompt = call_args[0][0][1]["content"]
        
        assert "Unique competitors mentioned (10):" in user_prompt
        assert "CompetitorOrg" in user_prompt

@pytest.mark.asyncio
@patch("app.services.prd.generator.LLMWrapper")
async def test_cache_mechanics_prevents_second_llm_call(mock_llm_wrapper_cls, mock_session, valid_prd_data):
    # AC 6: Idempotency - Second identical request returns cache HIT and does NOT call LLM again.
    _prd_cache._cache.clear()
    
    mock_llm_instance = AsyncMock()
    mock_llm_instance.acompletion.return_value = MagicMock(text=json.dumps(valid_prd_data))
    mock_llm_wrapper_cls.return_value = mock_llm_instance

    req = PRDGenerateRequest(theme="Compiler", segments=["Enterprise"], time_window_days=30, include_competitors=False)
    
    # First call: Cache MISS
    res1, cache_hit1 = await generate_prd(req, mock_session)
    assert cache_hit1 is False
    assert res1.title == "PRD: Test Theme"
    assert mock_llm_instance.acompletion.call_count == 1
    
    # Second call: Cache HIT (LLM should NOT be called again)
    res2, cache_hit2 = await generate_prd(req, mock_session)
    assert cache_hit2 is True
    assert res2.title == "PRD: Test Theme"
    assert mock_llm_instance.acompletion.call_count == 1  # Still 1! Proves cache works.

@patch("app.api.v1.prd.generate_prd")
def test_api_cache_headers(mock_generate_prd, valid_prd_data):
    # AC 6 (HTTP level): Verify X-PRD-Cache header is set correctly by the endpoint
    mock_generate_prd.return_value = (PRDResponse(**valid_prd_data), False)
    response1 = client.post("/api/v1/prd/generate", json={"theme": "Test", "segments": ["Ent"], "time_window_days": 30, "include_competitors": False, "format": "markdown"})
    assert response1.status_code == 200
    assert response1.headers.get("X-PRD-Cache") == "MISS"

    mock_generate_prd.return_value = (PRDResponse(**valid_prd_data), True)
    response2 = client.post("/api/v1/prd/generate", json={"theme": "Test", "segments": ["Ent"], "time_window_days": 30, "include_competitors": False, "format": "markdown"})
    assert response2.status_code == 200
    assert response2.headers.get("X-PRD-Cache") == "HIT"

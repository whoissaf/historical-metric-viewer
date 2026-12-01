import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.tasks.classification import classify_pain_point, ClassificationResult
from app.tasks.theme_extraction import extract_themes, ThemeResult
from app.schemas.pain_point import PainPoint

class MockPainPoint:
    def __init__(self, title="Test", body="Test body", id=None):
        self.title = title
        self.body = body
        self.id = id

@pytest.mark.asyncio
async def test_classify_pain_point_success():
    mock_pp = MockPainPoint(title="Billing issue", body="I was charged twice")
    
    mock_response = MagicMock()
    mock_response.text = '{"sentiment_score": 0.5, "category": "billing", "urgency": "high", "confidence": 0.9}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        result = await classify_pain_point(mock_pp)
        
        assert isinstance(result, ClassificationResult)
        assert result.sentiment_score == 0.5
        assert result.category == "billing"
        assert result.urgency == "high"
        assert result.confidence == 0.9

@pytest.mark.asyncio
async def test_classify_pain_point_out_of_range():
    mock_pp = MockPainPoint(title="Test", body="Test")
    
    mock_response = MagicMock()
    mock_response.text = '{"sentiment_score": 1.5, "category": "test", "urgency": "low", "confidence": 0.5}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        with pytest.raises(ValueError, match="out_of_range_sentiment"):
            await classify_pain_point(mock_pp)

@pytest.mark.asyncio
async def test_extract_themes_success():
    mock_pp = MockPainPoint(title="Pricing complaint", body="Too expensive")
    
    mock_response = MagicMock()
    mock_response.text = '{"themes": ["pricing", "value"], "primary_theme": "pricing"}'
    
    with patch("app.llm.LLMWrapper") as mock_wrapper_class:
        mock_wrapper = AsyncMock()
        mock_wrapper.acompletion.return_value = mock_response
        mock_wrapper_class.return_value = mock_wrapper
        
        result = await extract_themes(mock_pp)
        
        assert isinstance(result, ThemeResult)
        assert result.themes == ["pricing", "value"]
        assert result.primary_theme == "pricing"
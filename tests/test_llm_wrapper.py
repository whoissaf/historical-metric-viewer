import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import litellm

from app.llm.wrapper import LLMWrapper, AllProvidersFailed, CompletionResponse
from app.llm.providers import PROVIDER_MAP, PROVIDER_ORDER, get_provider_config, ConfigurationError

def test_provider_map_has_correct_providers():
    expected = ["openrouter", "gemini", "groq", "cerebras", "mistral", "nvidia_nim"]
    assert list(PROVIDER_MAP.keys()) == expected
    assert PROVIDER_ORDER == expected

def test_openrouter_config():
    config = PROVIDER_MAP["openrouter"]
    assert config.api_key_env == "OPENROUTER_API_KEY"
    assert config.base_url == "https://openrouter.ai/api/v1"
    assert config.default_model == "openrouter/auto"

def test_gemini_config():
    config = PROVIDER_MAP["gemini"]
    assert config.api_key_env == "GEMINI_API_KEY"
    assert config.base_url == "https://generativelanguage.googleapis.com/v1beta/openai/"
    assert config.default_model == "gemini-1.5-flash"

def test_get_provider_config_missing_key():
    import os
    # Ensure the env var is not set
    if "OPENROUTER_API_KEY" in os.environ:
        del os.environ["OPENROUTER_API_KEY"]
    
    with pytest.raises(ConfigurationError):
        get_provider_config("openrouter")

def test_get_provider_config_unknown():
    with pytest.raises(ConfigurationError):
        get_provider_config("unknown_provider")

@pytest.mark.asyncio
async def test_acompletion_success():
    wrapper = LLMWrapper(provider_order=["openrouter"], max_attempts=1)
    
    # Mock litellm.acompletion
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Hello!"))]
    mock_response.usage = MagicMock(prompt_tokens=10, completion_tokens=5, total_tokens=15)
    
    with patch("app.llm.wrapper.litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
        mock_acompletion.return_value = mock_response
        
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test_key"}):
            result = await wrapper.acompletion([{"role": "user", "content": "hi"}], model="test-model")
        
        assert isinstance(result, CompletionResponse)
        assert result.text == "Hello!"
        assert result.usage.prompt_tokens == 10
        assert result.usage.completion_tokens == 5
        assert result.audit.provider == "openrouter"
        assert result.audit.cost_usd >= 0

@pytest.mark.asyncio
async def test_fallback_chain():
    wrapper = LLMWrapper(provider_order=["openrouter", "gemini"], max_attempts=2)
    
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Gemini response"))]
    mock_response.usage = MagicMock(prompt_tokens=5, completion_tokens=3, total_tokens=8)
    
    with patch("app.llm.wrapper.litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
        # First call fails, second succeeds
        mock_acompletion.side_effect = [
            Exception("Rate limit"),
            mock_response
        ]
        
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test_key", "GEMINI_API_KEY": "test_key"}):
            result = await wrapper.acompletion([{"role": "user", "content": "hi"}])
        
        assert result.text == "Gemini response"
        assert result.audit.provider == "gemini"
        assert mock_acompletion.call_count == 2

@pytest.mark.asyncio
async def test_all_providers_failed():
    wrapper = LLMWrapper(provider_order=["openrouter", "gemini"], max_attempts=2)
    
    with patch("app.llm.wrapper.litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
        mock_acompletion.side_effect = Exception("API Error")
        
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test_key", "GEMINI_API_KEY": "test_key"}):
            with pytest.raises(AllProvidersFailed) as exc_info:
                await wrapper.acompletion([{"role": "user", "content": "hi"}])
            
            assert len(exc_info.value.errors) == 2

@pytest.mark.asyncio
async def test_litellm_completion_cost_called():
    wrapper = LLMWrapper(provider_order=["openrouter"], max_attempts=1)
    
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Hello!"))]
    mock_response.usage = MagicMock(prompt_tokens=10, completion_tokens=5, total_tokens=15)
    
    with patch("app.llm.wrapper.litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
        with patch("app.llm.wrapper.litellm.completion_cost", return_value=0.001) as mock_cost:
            mock_acompletion.return_value = mock_response
            
            with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test_key"}):
                result = await wrapper.acompletion([{"role": "user", "content": "hi"}])
            
            mock_cost.assert_called_once_with(mock_response)
            assert result.audit.cost_usd == 0.001
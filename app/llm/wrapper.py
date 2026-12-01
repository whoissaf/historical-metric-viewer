import os
import time
import litellm
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from app.llm.providers import PROVIDER_MAP, PROVIDER_ORDER, get_provider_config, ConfigurationError
from app.llm.audit import AuditMeta

@dataclass
class Usage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

@dataclass
class CompletionResponse:
    text: str
    usage: Usage
    audit: AuditMeta

class AllProvidersFailed(Exception):
    def __init__(self, errors: List[Exception]):
        self.errors = errors
        super().__init__(f"All providers failed: {[str(e) for e in errors]}")

class LLMWrapper:
    def __init__(self, provider_order: Optional[List[str]] = None, max_attempts: int = 3):
        self.provider_order = provider_order or PROVIDER_ORDER
        self.max_attempts = max_attempts
    
    async def acompletion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        **kwargs
    ) -> CompletionResponse:
        errors = []
        
        for provider_name in self.provider_order[:self.max_attempts]:
            try:
                config = get_provider_config(provider_name)
                
                # Use litellm with the provider's base URL and API key
                litellm_params = {
                    "model": model or config.default_model,
                    "messages": messages,
                    "api_key": os.getenv(config.api_key_env),
                    "base_url": config.base_url,
                    "max_tokens": kwargs.get("max_tokens", config.max_tokens),
                    "temperature": kwargs.get("temperature", 0.7),
                }
                
                start_time = time.time()
                response = await litellm.acompletion(**litellm_params)
                latency_ms = int((time.time() - start_time) * 1000)
                
                # Extract response text
                text = response.choices[0].message.content or ""
                
                # Extract usage
                usage_data = response.usage
                prompt_tokens = usage_data.prompt_tokens if usage_data else 0
                completion_tokens = usage_data.completion_tokens if usage_data else 0
                total_tokens = usage_data.total_tokens if usage_data else 0
                
                # Calculate cost using litellm.completion_cost
                cost_usd = 0.0
                try:
                    cost_usd = litellm.completion_cost(response)
                except Exception:
                    pass  # Cost calculation failed, use 0
                
                usage = Usage(
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens
                )
                
                audit = AuditMeta(
                    provider=provider_name,
                    model=litellm_params["model"],
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    latency_ms=latency_ms,
                    cost_usd=cost_usd,
                    timestamp=time.time()
                )
                
                return CompletionResponse(text=text, usage=usage, audit=audit)
                
            except Exception as e:
                errors.append(e)
                continue
        
        raise AllProvidersFailed(errors)
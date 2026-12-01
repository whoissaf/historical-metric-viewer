import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class ProviderConfig:
    api_key_env: str
    base_url: str
    default_model: str
    max_tokens: int = 4096

PROVIDER_MAP = {
    "openrouter": ProviderConfig(
        api_key_env="OPENROUTER_API_KEY",
        base_url="https://openrouter.ai/api/v1",
        default_model="openrouter/auto",
        max_tokens=4096
    ),
    "gemini": ProviderConfig(
        api_key_env="GEMINI_API_KEY",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        default_model="gemini-1.5-flash",
        max_tokens=8192
    ),
    "groq": ProviderConfig(
        api_key_env="GROQ_API_KEY",
        base_url="https://api.groq.com/openai/v1",
        default_model="llama-3.1-8b-instant",
        max_tokens=8192
    ),
    "cerebras": ProviderConfig(
        api_key_env="CEREBRAS_API_KEY",
        base_url="https://api.cerebras.ai/v1",
        default_model="llama3.1-8b",
        max_tokens=8192
    ),
    "mistral": ProviderConfig(
        api_key_env="MISTRAL_API_KEY",
        base_url="https://api.mistral.ai/v1",
        default_model="mistral-small-latest",
        max_tokens=8192
    ),
    "nvidia_nim": ProviderConfig(
        api_key_env="NVIDIA_NIM_API_KEY",
        base_url="https://integrate.api.nvidia.com/v1",
        default_model="nvidia/nemotron-3-ultra",
        max_tokens=4096
    ),
}

PROVIDER_ORDER = ["openrouter", "gemini", "groq", "cerebras", "mistral", "nvidia_nim"]

class ConfigurationError(Exception):
    pass

def get_provider_config(provider: str) -> ProviderConfig:
    if provider not in PROVIDER_MAP:
        raise ConfigurationError(f"Unknown provider: {provider}")
    config = PROVIDER_MAP[provider]
    api_key = os.getenv(config.api_key_env)
    if not api_key:
        raise ConfigurationError(f"Missing API key for {provider}: {config.api_key_env} not set")
    return config
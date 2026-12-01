"""Shared test fixtures and env setup."""
import os

# Set env BEFORE any app module is imported.
# AC #2 requires ADMIN_API_KEY to be set; tests use a fixed valid key.
os.environ.setdefault("ADMIN_API_KEY", "test_" + "x" * 32)
os.environ.setdefault("OPENAI_API_KEY", "test-openai-key")
os.environ.setdefault("OPENROUTER_API_KEY", "test-openrouter-key")
os.environ.setdefault("GEMINI_API_KEY", "test-gemini-key")
os.environ.setdefault("GROQ_API_KEY", "test-groq-key")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

import pytest_asyncio
from app.db.models import Base
from app.db.session import engine


@pytest_asyncio.fixture
async def db():
    """Fresh in-memory DB per test."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

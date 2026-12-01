from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    ADMIN_API_KEY: str
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

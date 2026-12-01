from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    llm_model: str = "gpt-4o-mini"

    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "painpoint-aggregator/0.1"

    database_url: str = "sqlite+aiosqlite:///./data/app.db"
    log_level: str = "INFO"


settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # SQLAlchemy URL, e.g. sqlite:///./registry.db or postgresql+psycopg://user:pass@host/registry
    database_url: str


settings = Settings()

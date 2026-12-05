from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    registry_url: str
    weather_url: str
    upstream_timeout_seconds: float


settings = Settings()

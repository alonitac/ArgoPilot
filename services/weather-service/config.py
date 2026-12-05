from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    open_meteo_base_url: str
    # Open-Meteo's free tier needs no key. Kept so a paid plan is a config change.
    open_meteo_api_key: str = ""
    provider_timeout_seconds: float
    provider_retries: int
    # A cached forecast younger than this is served without calling the provider.
    forecast_fresh_seconds: float
    # A cached forecast older than this is never served, not even as stale.
    forecast_max_stale_seconds: float


settings = Settings()

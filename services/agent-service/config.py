from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    registry_url: str
    planner_url: str
    upstream_timeout_seconds: float
    aws_region: str
    # Named AWS profile from ~/.aws. Read from .env here, so it does not depend on the process environment.
    aws_profile: str | None = None
    # Bedrock model ID. AWS credentials come from the standard chain (AWS_ACCESS_KEY_ID, AWS_PROFILE, ...).
    agent_model: str = "anthropic.claude-opus-5-5"


settings = Settings()

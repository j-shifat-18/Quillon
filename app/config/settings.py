
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # GitHub
    github_token: str
    github_repo: str
    github_branch: str = "main"

    # OpenAI
    openai_api_key: str
    openai_model: str = "gpt-4.1-mini"

    # Reporting
    report_period_days: int = 7

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

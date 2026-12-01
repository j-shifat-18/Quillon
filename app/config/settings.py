
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # GitHub
    github_token: str
    github_repo: str
    github_branch: str = "main"

    # Upper bound on commits fetched per run (each commit
    # needs one extra API request to load its files).
    max_commits: int = 200

    # OpenAI
    openai_api_key: str
    openai_model: str = "gpt-4.1-mini"

    # Approximate size budget (characters) for the GitHub data
    # embedded in a single prompt. ~4 chars per token, so the
    # default of 300k chars is roughly 75k tokens.
    max_prompt_chars: int = 300_000

    # Reporting
    report_period_days: int = 7

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    """
    Load settings lazily, on first use, and cache them.

    Loading at import time made every module that imported
    the config crash when no valid .env was present (e.g. in
    unit tests). Tests can call ``get_settings.cache_clear()``
    after patching environment variables.
    """
    return Settings()

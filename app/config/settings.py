
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # GitHub
    github_token: str
    github_repo: str
    # Comma separated branch names, or "*" for every branch.
    github_branches: str = "main"

    # Deprecated single-branch setting, kept only so an old
    # .env with GITHUB_BRANCH is not silently ignored.
    github_branch: str | None = None

    # Upper bound on branches analysed (mainly for "*").
    max_branches: int = 20

    # Upper bound on commits fetched per run, across all
    # branches (each commit needs one extra API request to
    # load its files).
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

    @model_validator(mode="after")
    def _migrate_github_branch(self):
        if self.github_branch and "github_branches" not in self.model_fields_set:
            print(
                "Warning: GITHUB_BRANCH is deprecated; "
                "use GITHUB_BRANCHES instead."
            )
            self.github_branches = self.github_branch
        return self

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

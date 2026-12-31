"""Configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Runtime settings for PR Guard AI."""

    github_app_id: str
    github_private_key: str
    github_webhook_secret: str
    database_path: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    github_api_base: str = "https://api.github.com"

    @classmethod
    def from_env(cls) -> Settings:
        raw_key = os.getenv("GITHUB_PRIVATE_KEY", "")
        # Deployment platforms often escape newlines in PEM env vars.
        pem_key = raw_key.replace("\\n", "\n") if raw_key else ""
        return cls(
            github_app_id=os.getenv("GITHUB_APP_ID", ""),
            github_private_key=pem_key,
            github_webhook_secret=os.getenv("GITHUB_WEBHOOK_SECRET", ""),
            database_path=os.getenv("DATABASE_PATH", "pr_guard.db"),
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            github_api_base=os.getenv("GITHUB_API_BASE", "https://api.github.com").rstrip("/"),
        )

"""Configuration loaded from environment variables."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def load_app_credentials(path: str | Path) -> dict[str, str]:
    """Load persisted GitHub App manifest credentials if present."""
    target = Path(path)
    if not target.is_file():
        return {}
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items() if v is not None}


def save_app_credentials(path: str | Path, payload: dict[str, Any]) -> None:
    """Persist GitHub App credentials with owner-only permissions (0600)."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.chmod(target, 0o600)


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
    app_credentials_path: str = ""
    expected_app_owner: str = ""

    @classmethod
    def from_env(cls) -> Settings:
        raw_key = os.getenv("GITHUB_PRIVATE_KEY", "")
        # Deployment platforms often escape newlines in PEM env vars.
        pem_key = raw_key.replace("\\n", "\n") if raw_key else ""
        database_path = os.getenv("DATABASE_PATH", "pr_guard.db")
        creds_path = os.getenv("APP_CREDENTIALS_PATH") or str(Path(database_path).parent / "app_credentials.json")

        app_id = os.getenv("GITHUB_APP_ID", "")
        webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
        if not app_id and not pem_key:
            saved = load_app_credentials(creds_path)
            if saved.get("app_id") and saved.get("private_key"):
                app_id = saved["app_id"]
                pem_key = saved["private_key"]
                webhook_secret = saved.get("webhook_secret") or webhook_secret

        return cls(
            github_app_id=app_id,
            github_private_key=pem_key,
            github_webhook_secret=webhook_secret,
            database_path=database_path,
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            github_api_base=os.getenv("GITHUB_API_BASE", "https://api.github.com").rstrip("/"),
            app_credentials_path=creds_path,
            expected_app_owner=os.getenv("EXPECTED_APP_OWNER", ""),
        )

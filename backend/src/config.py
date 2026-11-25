"""Centralized configuration and filesystem paths for AuraVibe.

All filesystem paths in the backend come from this module.
No other module should hardcode `auravibe/`, `data/`, or `used_ids.txt`.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
RESOURCES_DIR = Path(__file__).resolve().parent / "resources"


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_prefix="AURAVIBE_",
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    data_dir: Path = Field(default=REPO_ROOT / "data")
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8765)
    browser_session: str = Field(default="auravibe-b225eeac6ef5")
    account: str = Field(default="surdma")
    user_id: str = Field(default="4143323021")
    queue_max_age_minutes: int = Field(default=60, ge=1)
    log_level: str = Field(default="INFO")
    cors_origins: str = Field(
        default=(
            "http://127.0.0.1:4173,http://localhost:4173,"
            "http://127.0.0.1:5173,http://localhost:5173,"
            "http://127.0.0.1:8000,http://localhost:8000,"
            "http://127.0.0.1:8765,http://localhost:8765"
        )
    )

    # Legacy root paths (used only by `db import-legacy` before Phase 5 removal)
    legacy_root: Path = Field(default=REPO_ROOT)

    @property
    def resolved_data_dir(self) -> Path:
        if self.data_dir.is_absolute():
            return self.data_dir
        return (REPO_ROOT / self.data_dir).resolve()

    @property
    def db_path(self) -> Path:
        return self.resolved_data_dir / "auravibe.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path.as_posix()}"

    @property
    def inbox_dir(self) -> Path:
        return self.resolved_data_dir / "inbox"

    @property
    def mentions_dir(self) -> Path:
        return self.inbox_dir / "mentions"

    @property
    def archive_dir(self) -> Path:
        return self.resolved_data_dir / "archive"

    @property
    def legacy_archive_dir(self) -> Path:
        return self.archive_dir / "legacy"

    @property
    def backups_dir(self) -> Path:
        return self.resolved_data_dir / "backups"

    @property
    def logs_dir(self) -> Path:
        return self.resolved_data_dir / "logs"

    @property
    def resources_dir(self) -> Path:
        return RESOURCES_DIR

    @property
    def prompts_dir(self) -> Path:
        return RESOURCES_DIR / "prompts"

    @property
    def system_prompt_path(self) -> Path:
        return self.prompts_dir / "SYSTEM_PROMPT.md"

    @property
    def playbook_path(self) -> Path:
        return self.prompts_dir / "AURAVIBE_PLAYBOOK.md"

    @property
    def draft_schema_path(self) -> Path:
        return RESOURCES_DIR / "batch-draft.schema.json"

    @property
    def seed_accounts_path(self) -> Path:
        return RESOURCES_DIR / "seed_accounts.json"

    def ensure_data_dirs(self) -> None:
        for d in (
            self.resolved_data_dir,
            self.inbox_dir,
            self.mentions_dir,
            self.archive_dir,
            self.legacy_archive_dir,
            self.backups_dir,
            self.logs_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)

    def default_app_settings(self) -> dict[str, Any]:
        return {
            "account": self.account,
            "user_id": self.user_id,
            "mode": "on-demand",
            "niche_lock": True,
            "browser": {
                "tool": "agent-browser",
                "session": self.browser_session,
                "auto_connect": True,
                "pin_tab": True,
                "tab_hint": "t4",
                "target_url": "https://x.com/home",
                "isolated_browser_allowed": False,
            },
            "headless_mode": True,
            "autonomous_mode": False,
            "autonomous_controls": {
                "auto_reply": True,
                "auto_quote": False,
                "auto_like": True,
                "auto_original": False,
                "stagger_minutes": 12,
            },
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

"""Runtime app_settings key-value repository."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.config import Settings, get_settings
from src.db.models import AppSettingORM


class SettingsRepository:
    def __init__(self, session: Session, settings: Settings | None = None) -> None:
        self.session = session
        self.settings = settings or get_settings()

    def get_all(self) -> dict[str, Any]:
        merged = self.settings.default_app_settings()
        rows = self.session.scalars(select(AppSettingORM)).all()
        for row in rows:
            try:
                val = json.loads(row.value_json)
            except json.JSONDecodeError:
                continue
            if row.key in ("browser", "autonomous_controls") and isinstance(val, dict):
                merged[row.key].update(val)
            else:
                merged[row.key] = val
        return merged

    def set_key(self, key: str, value: Any) -> dict[str, Any]:
        encoded = json.dumps(value)
        existing = self.session.get(AppSettingORM, key)
        if existing is not None:
            existing.value_json = encoded
        else:
            self.session.add(AppSettingORM(key=key, value_json=encoded))
        self.session.flush()
        return self.get_all()

    def update_many(self, updates: dict[str, Any]) -> dict[str, Any]:
        current = self.get_all()
        for key, value in updates.items():
            if key in ("browser", "autonomous_controls") and isinstance(value, dict):
                merged_sub = dict(current.get(key) or {})
                merged_sub.update({k: v for k, v in value.items() if v is not None})
                self.set_key(key, merged_sub)
            elif value is not None:
                self.set_key(key, value)
        return self.get_all()

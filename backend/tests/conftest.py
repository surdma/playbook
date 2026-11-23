"""Shared pytest fixtures for AuraVibe backend tests."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from src.config import Settings
from src.db.base import create_db_engine, create_session_factory, init_db


@pytest.fixture()
def tmp_settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "data"
    cfg = Settings(data_dir=data_dir)
    cfg.ensure_data_dirs()
    return cfg


@pytest.fixture()
def db_session(tmp_settings: Settings) -> Generator[Session, None, None]:
    engine = create_db_engine(settings=tmp_settings)
    init_db(engine)
    factory = create_session_factory(engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()

"""Unit tests for multi-field draft batch validation."""

from __future__ import annotations

import pytest

from src.config import get_settings
from src.domain.exceptions import BatchValidationError
from src.services.ingestion import validate_draft_payload


def test_validation_reports_all_offending_fields() -> None:
    schema_path = get_settings().draft_schema_path
    bad_payload = {
        "run": "on-demand",
        "date": "23-11-2026",  # invalid date pattern
        "account": "wrong_user",  # must be surdma
        "user_id": "0000",  # must be 4143323021
        # missing window, status, queue
    }
    with pytest.raises(BatchValidationError) as exc_info:
        validate_draft_payload(bad_payload, schema_path)
    errors = exc_info.value.errors
    assert len(errors) >= 4
    paths = {e.path for e in errors}
    assert "date" in paths
    assert "account" in paths
    assert "user_id" in paths

"""Domain exceptions mapped cleanly to HTTP responses and CLI exit codes."""

from __future__ import annotations

from dataclasses import dataclass


class AuraVibeError(Exception):
    """Base error for all AuraVibe domain failures."""

    code: str = "auravibe_error"
    status_code: int = 500


@dataclass
class FieldError:
    path: str
    message: str


class BatchValidationError(AuraVibeError):
    """Raised when a draft batch JSON violates schema or invariants."""

    code = "batch_validation_error"
    status_code = 422

    def __init__(self, errors: list[FieldError], message: str = "Batch draft validation failed") -> None:
        self.errors = errors
        summary = "; ".join(f"{e.path}: {e.message}" for e in errors)
        super().__init__(f"{message}: {summary}" if summary else message)


class BatchNotFoundError(AuraVibeError):
    code = "batch_not_found"
    status_code = 404


class ItemNotFoundError(AuraVibeError):
    code = "item_not_found"
    status_code = 404


class LikeTargetNotFoundError(AuraVibeError):
    code = "like_target_not_found"
    status_code = 404


class BrowserUnavailableError(AuraVibeError):
    code = "browser_unavailable"
    status_code = 503


class InvalidActionError(AuraVibeError):
    code = "invalid_action"
    status_code = 400

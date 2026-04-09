"""Compatibility facade for background task helpers.

The application now imports queue helpers directly from ``app.worker.jobs``.
This module remains as a stable public surface and resolves symbols lazily to
avoid circular imports during application startup.
"""

from __future__ import annotations

from collections.abc import Callable
from importlib import import_module
from typing import Any


_EXPORT_MAP: dict[str, tuple[str, str]] = {
    "dispatch_notification_event_task": (
        "app.worker.jobs.notifications",
        "dispatch_notification_event_task",
    ),
    "dispatch_pending_notification_events_task": (
        "app.worker.jobs.notifications",
        "dispatch_pending_notification_events_task",
    ),
    "enqueue_bulk_transaction_scoring": (
        "app.worker.jobs.transactions",
        "enqueue_bulk_transaction_scoring",
    ),
    "enqueue_daily_report_generation": (
        "app.worker.jobs.reports",
        "enqueue_daily_report_generation",
    ),
    "enqueue_notification_dispatch": (
        "app.worker.jobs.notifications",
        "enqueue_notification_dispatch",
    ),
    "enqueue_risk_recomputation": (
        "app.worker.jobs.risk",
        "enqueue_risk_recomputation",
    ),
    "enqueue_stale_case_reminders": (
        "app.worker.jobs.cases",
        "enqueue_stale_case_reminders",
    ),
    "enqueue_transaction_scoring": (
        "app.worker.jobs.transactions",
        "enqueue_transaction_scoring",
    ),
    "evaluate_transaction_batch_task": (
        "app.worker.jobs.transactions",
        "evaluate_transaction_batch_task",
    ),
    "evaluate_transaction_task": (
        "app.worker.jobs.transactions",
        "evaluate_transaction_task",
    ),
    "generate_daily_report_task": (
        "app.worker.jobs.reports",
        "generate_daily_report_task",
    ),
    "recompute_recent_risk_scores_task": (
        "app.worker.jobs.risk",
        "recompute_recent_risk_scores_task",
    ),
    "send_stale_case_reminders_task": (
        "app.worker.jobs.cases",
        "send_stale_case_reminders_task",
    ),
}

__all__ = sorted(_EXPORT_MAP)


def _resolve(name: str) -> Any:
    try:
        module_name, attribute_name = _EXPORT_MAP[name]
    except KeyError as exc:  # pragma: no cover - defensive guard
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from exc
    module = import_module(module_name)
    return getattr(module, attribute_name)


def __getattr__(name: str) -> Any:
    return _resolve(name)


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))

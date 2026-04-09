from __future__ import annotations

from dataclasses import dataclass
from string import Formatter
from typing import Any

from app.core.exceptions import APIError
from app.modules.notifications.models import NotificationChannel
from app.modules.notifications.schemas import RenderedNotificationContent


@dataclass(frozen=True)
class ChannelTemplate:
    subject_template: str | None
    body_template: str


class NotificationTemplateRegistry:
    def __init__(self, templates: dict[str, dict[str, ChannelTemplate]]) -> None:
        self._templates = templates

    def render(
        self,
        *,
        template_key: str,
        channel: str,
        context: dict[str, Any],
        fallback_subject: str | None = None,
    ) -> RenderedNotificationContent:
        try:
            channel_templates = self._templates[template_key]
        except KeyError as exc:
            raise APIError(
                status_code=500,
                code="notification_template_missing",
                message=f"Notification template '{template_key}' is not registered.",
            ) from exc
        try:
            template = channel_templates[channel]
        except KeyError as exc:
            raise APIError(
                status_code=500,
                code="notification_channel_template_missing",
                message=f"Notification template '{template_key}' does not support channel '{channel}'.",
            ) from exc

        formatter = Formatter()
        try:
            subject = (
                formatter.vformat(template.subject_template, args=(), kwargs=context)
                if template.subject_template is not None
                else fallback_subject
            )
            body = formatter.vformat(template.body_template, args=(), kwargs=context)
        except KeyError as exc:
            missing_key = str(exc).strip("'")
            raise APIError(
                status_code=500,
                code="notification_template_context_missing",
                message=(
                    f"Notification template '{template_key}' is missing required context key "
                    f"'{missing_key}'."
                ),
            ) from exc

        return RenderedNotificationContent(
            subject=subject,
            body=body,
            metadata={"template_key": template_key, "channel": channel},
        )


DEFAULT_NOTIFICATION_TEMPLATES: dict[str, dict[str, ChannelTemplate]] = {
    "alert_assignment": {
        NotificationChannel.EMAIL.value: ChannelTemplate(
            subject_template="Alert assigned: {alert_title}",
            body_template=(
                "You have been assigned alert {alert_id}.\n\n"
                "Title: {alert_title}\n"
                "Severity: {severity}\n"
                "Status: {status}\n"
                "Rule: {rule_code}\n"
                "Please review the alert in the analyst console."
            ),
        ),
        NotificationChannel.SMS.value: ChannelTemplate(
            subject_template=None,
            body_template=(
                "Helix alert assigned: {alert_title} ({severity}). "
                "Rule {rule_code}. Review alert {alert_id}."
            ),
        ),
    },
    "alert_escalation": {
        NotificationChannel.EMAIL.value: ChannelTemplate(
            subject_template="Alert escalated: {alert_title}",
            body_template=(
                "Alert {alert_id} has been escalated.\n\n"
                "Title: {alert_title}\n"
                "Severity: {severity}\n"
                "Status: {status}\n"
                "Rule: {rule_code}\n"
                "Please prioritize follow-up."
            ),
        ),
        NotificationChannel.SMS.value: ChannelTemplate(
            subject_template=None,
            body_template=(
                "Helix alert escalated: {alert_title} ({severity}). "
                "Status {status}. Investigate alert {alert_id}."
            ),
        ),
    },
    "case_escalation": {
        NotificationChannel.EMAIL.value: ChannelTemplate(
            subject_template="Case escalation: {case_number}",
            body_template=(
                "Investigation case {case_number} requires attention.\n\n"
                "Title: {case_title}\n"
                "Previous status: {previous_status}\n"
                "Current status: {status}\n"
                "Priority: {priority}\n"
                "{resolution_summary}\n"
                "Open the case workspace for details."
            ),
        ),
        NotificationChannel.SMS.value: ChannelTemplate(
            subject_template=None,
            body_template=(
                "Helix case escalation {case_number}: {status}. "
                "Priority {priority}. Review the case immediately."
            ),
        ),
    },
    "case_assignment": {
        NotificationChannel.EMAIL.value: ChannelTemplate(
            subject_template="Case assigned: {case_number}",
            body_template=(
                "You have been assigned case {case_number}.\n\n"
                "Title: {case_title}\n"
                "Status: {status}\n"
                "Priority: {priority}\n"
                "Summary: {summary}"
            ),
        ),
        NotificationChannel.SMS.value: ChannelTemplate(
            subject_template=None,
            body_template=(
                "Helix case assigned: {case_number} ({priority}). "
                "Status {status}. Please review."
            ),
        ),
    },
    "stale_case_reminder": {
        NotificationChannel.EMAIL.value: ChannelTemplate(
            subject_template="Stale case reminder: {case_number}",
            body_template=(
                "Case {case_number} has been inactive longer than the configured threshold.\n\n"
                "Title: {title}\n"
                "Status: {status}\n"
                "Priority: {priority}\n"
                "Last updated at: {updated_at}"
            ),
        ),
        NotificationChannel.SMS.value: ChannelTemplate(
            subject_template=None,
            body_template=(
                "Helix reminder: case {case_number} is stale. "
                "Status {status}. Please update the case."
            ),
        ),
    },
}

template_registry = NotificationTemplateRegistry(DEFAULT_NOTIFICATION_TEMPLATES)


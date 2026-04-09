from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", "../../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    project_name: str = "Mobile Money Fraud Monitoring System"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    frontend_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    trusted_hosts: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1", "testserver", "backend", "frontend"]
    )

    database_url: str = "postgresql+psycopg://fraud_app:change_me@localhost:5432/fraud_monitoring"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_default_queue: str = "default"
    celery_transactions_queue: str = "transactions"
    celery_notifications_queue: str = "notifications"
    celery_reports_queue: str = "reports"
    celery_risk_queue: str = "risk"
    celery_cases_queue: str = "cases"
    celery_worker_prefetch_multiplier: int = 1
    celery_task_soft_time_limit_seconds: int = 300
    celery_task_time_limit_seconds: int = 360
    celery_default_retry_limit: int = 5
    notification_dispatch_interval_minutes: int = 1
    notification_email_provider: str = "mock_email"
    notification_sms_provider: str = "mock_sms"
    notification_email_from_address: str = "no-reply@helix.example.com"
    notification_sms_sender_id: str = "HELIX"
    notification_max_attempts: int = 5
    notification_retry_base_delay_seconds: int = 60
    notification_retry_max_delay_seconds: int = 3600
    risk_recompute_interval_minutes: int = 30
    risk_recompute_lookback_hours: int = 24
    risk_recompute_batch_size: int = 250
    stale_case_reminder_interval_minutes: int = 60
    stale_case_reminder_age_hours: int = 24
    stale_case_reminder_dedup_hours: int = 24
    stale_case_reminder_batch_size: int = 100
    daily_report_hour_utc: int = 1
    daily_report_minute_utc: int = 0

    jwt_issuer: str = "fraud-monitoring-platform"
    jwt_audience: str = "fraud-monitoring-users"
    jwt_algorithm: str = "HS256"
    jwt_access_secret: str = Field(
        default="change_me_access_secret_value_please_replace_before_production",
        min_length=32,
    )
    jwt_refresh_secret: str = Field(
        default="change_me_refresh_secret_value_please_replace_before_production",
        min_length=32,
    )
    access_token_expire_minutes: int = 15
    refresh_token_expire_minutes: int = 60 * 24 * 7
    realtime_token_expire_minutes: int = 5
    auth_max_failed_login_attempts: int = 5
    auth_lockout_minutes: int = 15
    auth_rate_limit_requests: int = 30
    auth_rate_limit_window_seconds: int = 60
    seed_admin_email: str = "admin@helix.example.com"
    seed_admin_full_name: str = "Platform Administrator"
    seed_admin_password: str | None = None

    audit_log_enabled: bool = True
    structured_log_level: str = "INFO"
    async_tasks_eager: bool = False
    default_alert_threshold: int = 70
    sql_echo: bool = False
    max_request_body_bytes: int = 1_048_576

    page_size_default: int = 25
    page_size_max: int = 100
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )
    realtime_alert_poll_seconds: int = 3

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("trusted_hosts", mode="before")
    @classmethod
    def parse_trusted_hosts(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [host.strip() for host in value.split(",") if host.strip()]
        return value

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        if "*" in self.trusted_hosts and self.environment.lower() in {"production", "staging"}:
            raise ValueError("Wildcard trusted hosts are not allowed outside development.")
        if "*" in self.cors_origins and self.environment.lower() in {"production", "staging"}:
            raise ValueError("Wildcard CORS origins are not allowed outside development.")
        if self.environment.lower() in {"production", "staging"}:
            if self.jwt_access_secret.startswith("change_me") or self.jwt_refresh_secret.startswith("change_me"):
                raise ValueError("JWT secrets must be overridden with strong values outside development.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

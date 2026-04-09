from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import APIError
from app.modules.admin.models import SystemSetting
from app.modules.admin.schemas import (
    AdminUserResponse,
    FraudRuleAdminResponse,
    FraudRuleUpdateRequest,
    SystemSettingResponse,
    SystemSettingUpdateRequest,
)
from app.modules.audit.service import record_audit_event
from app.modules.fraud.models import FraudRule
from app.modules.users.models import User


def list_system_settings(db: Session) -> list[SystemSettingResponse]:
    settings = db.scalars(select(SystemSetting).order_by(SystemSetting.key.asc())).all()
    return [SystemSettingResponse.model_validate(setting) for setting in settings]


def _system_setting_snapshot(setting: SystemSetting) -> dict[str, object]:
    return {
        "key": setting.key,
        "value": setting.value,
        "description": setting.description,
        "updated_by_user_id": setting.updated_by_user_id,
    }


def _fraud_rule_snapshot(rule: FraudRule) -> dict[str, object]:
    return {
        "code": rule.code,
        "name": rule.name,
        "description": rule.description,
        "category": rule.category,
        "status": rule.status,
        "default_severity": rule.default_severity,
        "threshold_value": rule.threshold_value,
        "weight": rule.weight,
        "version": rule.version,
        "config_payload": rule.config_payload,
    }


def update_system_setting(
    db: Session,
    *,
    key: str,
    payload: SystemSettingUpdateRequest,
    actor_user_id: str,
    request,
) -> SystemSettingResponse:
    setting = db.scalar(select(SystemSetting).where(SystemSetting.key == key))
    if not setting:
        raise APIError(status_code=404, code="setting_not_found", message="Setting was not found")

    before_snapshot = _system_setting_snapshot(setting)
    setting.value = payload.value
    if payload.description is not None:
        setting.description = payload.description
    setting.updated_by_user_id = actor_user_id

    record_audit_event(
        db,
        action="admin.setting_updated",
        entity_type="system_setting",
        entity_id=setting.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={"key": key},
        before_snapshot=before_snapshot,
        after_snapshot=_system_setting_snapshot(setting),
        is_sensitive=True,
    )
    db.commit()
    db.refresh(setting)
    return SystemSettingResponse.model_validate(setting)


def list_users(db: Session) -> list[AdminUserResponse]:
    users = db.scalars(select(User).order_by(User.full_name.asc())).all()
    return [AdminUserResponse.model_validate(user) for user in users]


def list_fraud_rules(db: Session) -> list[FraudRuleAdminResponse]:
    rules = db.scalars(select(FraudRule).order_by(FraudRule.category.asc(), FraudRule.code.asc())).all()
    return [FraudRuleAdminResponse.model_validate(rule) for rule in rules]


def update_fraud_rule(
    db: Session,
    *,
    rule_id: str,
    payload: FraudRuleUpdateRequest,
    actor_user_id: str,
    request,
) -> FraudRuleAdminResponse:
    rule = db.scalar(select(FraudRule).where(FraudRule.id == rule_id))
    if not rule:
        raise APIError(status_code=404, code="fraud_rule_not_found", message="Fraud rule was not found")

    updates = payload.model_dump(exclude_none=True, exclude_unset=True)
    if not updates:
        raise APIError(status_code=400, code="no_rule_updates", message="No fraud rule updates were supplied")

    before_snapshot = _fraud_rule_snapshot(rule)
    for field, value in updates.items():
        setattr(rule, field, value)
    rule.version += 1

    record_audit_event(
        db,
        action="fraud.rule_updated",
        entity_type="fraud_rule",
        entity_id=rule.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={"code": rule.code, "updated_fields": sorted(updates)},
        before_snapshot=before_snapshot,
        after_snapshot=_fraud_rule_snapshot(rule),
        is_sensitive=True,
    )
    db.commit()
    db.refresh(rule)
    return FraudRuleAdminResponse.model_validate(rule)

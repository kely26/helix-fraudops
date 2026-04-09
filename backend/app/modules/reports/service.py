from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import case, extract, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import APIError
from app.core.pagination import Page, PageParams, build_page
from app.modules.accounts.models import WalletAccount
from app.modules.alerts.models import Alert, AlertEvent, AlertStatus
from app.modules.cases.models import Case, CaseStatus
from app.modules.devices.models import Device
from app.modules.reports.models import GeneratedReport, GeneratedReportStatus, GeneratedReportType
from app.modules.reports.schemas import (
    AnalystResponseTimeMetric,
    AppliedDashboardFilters,
    BreakdownEntry,
    DailyReportGenerationRequest,
    CaseResolutionStatistics,
    DailyTransactionHeatmapCell,
    DailyTransactionHeatmapResponse,
    DashboardAnalyticsResponse,
    DashboardFilterParams,
    DashboardOverviewResponse,
    DashboardSummaryMetrics,
    FraudLossPreventedEstimate,
    FraudTrendPoint,
    FraudTrendResponse,
    GeneratedReportResponse,
    MetricCard,
    TopRiskyDeviceEntry,
    TopRiskyWalletEntry,
)
from app.modules.transactions.models import Transaction

DEFAULT_LOOKBACK_DAYS = 30
DEFAULT_CURRENCY = "UGX"
SUSPICIOUS_SCORE_THRESHOLD = Decimal("70.00")
LOSS_PREVENTION_PLACEHOLDER_FACTOR = Decimal("0.65")
OPEN_CASE_STATUSES = {
    CaseStatus.NEW.value,
    CaseStatus.ACTIVE.value,
    CaseStatus.PENDING_EXTERNAL_INFO.value,
    CaseStatus.CONFIRMED_FRAUD.value,
}


def _to_float(value: Decimal | float | int | None) -> float:
    if value is None:
        return 0.0
    return round(float(value), 2)


def _to_date(value: Any) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    return date.fromisoformat(str(value))


def _build_applied_filters(filters: DashboardFilterParams) -> AppliedDashboardFilters:
    now = datetime.now(timezone.utc)
    date_to = filters.date_to or now
    date_from = filters.date_from or (date_to - timedelta(days=DEFAULT_LOOKBACK_DAYS))
    if date_from.tzinfo is None:
        date_from = date_from.replace(tzinfo=timezone.utc)
    else:
        date_from = date_from.astimezone(timezone.utc)
    if date_to.tzinfo is None:
        date_to = date_to.replace(tzinfo=timezone.utc)
    else:
        date_to = date_to.astimezone(timezone.utc)
    return AppliedDashboardFilters(
        date_from=date_from,
        date_to=date_to,
        provider=filters.provider,
        channel=filters.channel,
        top_n=filters.top_n,
    )


def _build_daily_report_filters(payload: DailyReportGenerationRequest) -> DashboardFilterParams:
    generated_for_date = payload.generated_for_date or (datetime.now(timezone.utc).date() - timedelta(days=1))
    start_of_day = datetime.combine(generated_for_date, datetime.min.time(), tzinfo=timezone.utc)
    end_of_day = datetime.combine(generated_for_date, datetime.max.time(), tzinfo=timezone.utc)
    return DashboardFilterParams(
        date_from=start_of_day,
        date_to=end_of_day,
        provider=payload.provider,
        channel=payload.channel,
        top_n=10,
    )


def _serialize_generated_report(report: GeneratedReport) -> GeneratedReportResponse:
    return GeneratedReportResponse.model_validate(report, from_attributes=True)


def _build_transaction_scope(filters: AppliedDashboardFilters):
    statement = (
        select(
            Transaction.id.label("transaction_id"),
            Transaction.source_account_id.label("source_account_id"),
            Transaction.destination_account_id.label("destination_account_id"),
            Transaction.amount.label("amount"),
            Transaction.currency.label("currency"),
            Transaction.risk_score.label("risk_score"),
            Transaction.device_id.label("device_id"),
            Transaction.location_country.label("location_country"),
            Transaction.channel.label("channel"),
            Transaction.occurred_at.label("occurred_at"),
            WalletAccount.provider.label("provider"),
        )
        .select_from(Transaction)
        .join(WalletAccount, WalletAccount.id == Transaction.source_account_id)
        .where(Transaction.occurred_at >= filters.date_from, Transaction.occurred_at <= filters.date_to)
    )
    if filters.provider:
        statement = statement.where(WalletAccount.provider == filters.provider)
    if filters.channel:
        statement = statement.where(Transaction.channel == filters.channel)
    return statement.subquery("transaction_scope")


def _build_case_scope(tx_scope):
    return (
        select(Case.id.label("case_id"))
        .select_from(Case)
        .join(Alert, Alert.case_id == Case.id)
        .join(tx_scope, tx_scope.c.transaction_id == Alert.transaction_id)
        .distinct()
        .subquery("case_scope")
    )


def _build_alert_severity_breakdown(db: Session, tx_scope) -> list[BreakdownEntry]:
    rows = db.execute(
        select(Alert.severity, func.count(Alert.id))
        .join(tx_scope, tx_scope.c.transaction_id == Alert.transaction_id)
        .group_by(Alert.severity)
        .order_by(func.count(Alert.id).desc(), Alert.severity.asc())
    ).all()
    return [BreakdownEntry(key=str(severity), count=int(count)) for severity, count in rows]


def _build_alert_status_breakdown(db: Session, tx_scope) -> list[BreakdownEntry]:
    rows = db.execute(
        select(Alert.status, func.count(Alert.id))
        .join(tx_scope, tx_scope.c.transaction_id == Alert.transaction_id)
        .group_by(Alert.status)
        .order_by(func.count(Alert.id).desc(), Alert.status.asc())
    ).all()
    return [BreakdownEntry(key=str(status), count=int(count)) for status, count in rows]


def _build_fraud_trend(db: Session, tx_scope) -> list[FraudTrendPoint]:
    rows = db.execute(
        select(
            func.date(Alert.detected_at).label("bucket_date"),
            func.count(Alert.id).label("alert_count"),
            func.sum(case((Alert.severity == "critical", 1), else_=0)).label("critical_count"),
            func.sum(case((tx_scope.c.risk_score >= SUSPICIOUS_SCORE_THRESHOLD, 1), else_=0)).label(
                "suspicious_transaction_count"
            ),
            func.coalesce(
                func.sum(case((tx_scope.c.risk_score >= SUSPICIOUS_SCORE_THRESHOLD, tx_scope.c.amount), else_=0)),
                0,
            ).label("suspicious_volume"),
        )
        .join(tx_scope, tx_scope.c.transaction_id == Alert.transaction_id)
        .group_by(func.date(Alert.detected_at))
        .order_by(func.date(Alert.detected_at).asc())
    ).all()
    return [
        FraudTrendPoint(
            date=_to_date(bucket_date),
            alert_count=int(alert_count or 0),
            critical_alert_count=int(critical_count or 0),
            suspicious_transaction_count=int(suspicious_transaction_count or 0),
            suspicious_volume=_to_float(suspicious_volume),
        )
        for bucket_date, alert_count, critical_count, suspicious_transaction_count, suspicious_volume in rows
    ]


def _build_top_risky_wallets(db: Session, tx_scope, *, top_n: int) -> list[TopRiskyWalletEntry]:
    suspicious_count = func.sum(case((tx_scope.c.risk_score >= SUSPICIOUS_SCORE_THRESHOLD, 1), else_=0))
    rows = db.execute(
        select(
            WalletAccount.id,
            WalletAccount.provider,
            WalletAccount.msisdn,
            WalletAccount.account_number_masked,
            WalletAccount.risk_score,
            func.avg(tx_scope.c.risk_score).label("avg_risk"),
            func.max(tx_scope.c.risk_score).label("max_risk"),
            suspicious_count.label("suspicious_count"),
            func.count(tx_scope.c.transaction_id).label("transaction_count"),
        )
        .join(tx_scope, tx_scope.c.source_account_id == WalletAccount.id)
        .group_by(
            WalletAccount.id,
            WalletAccount.provider,
            WalletAccount.msisdn,
            WalletAccount.account_number_masked,
            WalletAccount.risk_score,
        )
        .order_by(func.max(tx_scope.c.risk_score).desc(), func.avg(tx_scope.c.risk_score).desc())
        .limit(top_n)
    ).all()
    return [
        TopRiskyWalletEntry(
            wallet_account_id=wallet_id,
            provider=provider,
            msisdn=msisdn,
            account_number_masked=masked_number,
            current_risk_score=_to_float(current_risk_score),
            average_transaction_risk_score=_to_float(avg_risk),
            max_transaction_risk_score=_to_float(max_risk),
            suspicious_transaction_count=int(suspicious_transactions or 0),
            total_transactions=int(total_transactions or 0),
        )
        for (
            wallet_id,
            provider,
            msisdn,
            masked_number,
            current_risk_score,
            avg_risk,
            max_risk,
            suspicious_transactions,
            total_transactions,
        ) in rows
    ]


def _build_top_risky_devices(db: Session, tx_scope, *, top_n: int) -> list[TopRiskyDeviceEntry]:
    suspicious_count = func.sum(case((tx_scope.c.risk_score >= SUSPICIOUS_SCORE_THRESHOLD, 1), else_=0))
    rows = db.execute(
        select(
            tx_scope.c.device_id,
            Device.trust_level,
            Device.trust_score,
            func.avg(tx_scope.c.risk_score).label("avg_risk"),
            func.max(tx_scope.c.risk_score).label("max_risk"),
            suspicious_count.label("suspicious_count"),
            func.count(tx_scope.c.transaction_id).label("transaction_count"),
            func.max(tx_scope.c.location_country).label("recent_country_hint"),
        )
        .select_from(tx_scope)
        .outerjoin(Device, Device.device_fingerprint == tx_scope.c.device_id)
        .where(tx_scope.c.device_id.is_not(None))
        .group_by(tx_scope.c.device_id, Device.trust_level, Device.trust_score)
        .order_by(func.max(tx_scope.c.risk_score).desc(), func.avg(tx_scope.c.risk_score).desc())
        .limit(top_n)
    ).all()
    return [
        TopRiskyDeviceEntry(
            device_id=device_id,
            trust_level=trust_level,
            trust_score=_to_float(trust_score) if trust_score is not None else None,
            average_transaction_risk_score=_to_float(avg_risk),
            max_transaction_risk_score=_to_float(max_risk),
            suspicious_transaction_count=int(suspicious_transactions or 0),
            total_transactions=int(total_transactions or 0),
            recent_country_hint=recent_country_hint,
        )
        for (
            device_id,
            trust_level,
            trust_score,
            avg_risk,
            max_risk,
            suspicious_transactions,
            total_transactions,
            recent_country_hint,
        ) in rows
    ]


def _build_average_analyst_response_time(db: Session, tx_scope) -> AnalystResponseTimeMetric:
    first_response_subquery = (
        select(
            AlertEvent.alert_id.label("alert_id"),
            func.min(AlertEvent.occurred_at).label("first_response_at"),
        )
        .where(AlertEvent.actor_user_id.is_not(None))
        .group_by(AlertEvent.alert_id)
        .subquery("first_response")
    )
    rows = db.execute(
        select(Alert.detected_at, first_response_subquery.c.first_response_at)
        .join(tx_scope, tx_scope.c.transaction_id == Alert.transaction_id)
        .join(first_response_subquery, first_response_subquery.c.alert_id == Alert.id)
    ).all()
    response_minutes = [
        (first_response_at - detected_at).total_seconds() / 60
        for detected_at, first_response_at in rows
        if first_response_at and detected_at and first_response_at >= detected_at
    ]
    average_minutes = round(sum(response_minutes) / len(response_minutes), 2) if response_minutes else None
    return AnalystResponseTimeMetric(
        average_minutes=average_minutes,
        measured_alerts=len(response_minutes),
    )


def _build_fraud_loss_prevented_estimate(db: Session, tx_scope) -> FraudLossPreventedEstimate:
    confirmed_amount = db.scalar(
        select(func.coalesce(func.sum(tx_scope.c.amount), 0))
        .select_from(Alert)
        .join(tx_scope, tx_scope.c.transaction_id == Alert.transaction_id)
        .where(Alert.status == AlertStatus.CONFIRMED_FRAUD.value)
    ) or 0
    estimated_amount = Decimal(str(confirmed_amount)) * LOSS_PREVENTION_PLACEHOLDER_FACTOR
    dominant_currency = db.scalar(select(tx_scope.c.currency).limit(1)) or DEFAULT_CURRENCY
    return FraudLossPreventedEstimate(
        estimated_amount=_to_float(estimated_amount),
        currency=str(dominant_currency),
        methodology=(
            "Placeholder estimate based on confirmed fraud transaction value multiplied by "
            f"{LOSS_PREVENTION_PLACEHOLDER_FACTOR}."
        ),
        is_placeholder=True,
    )


def _build_daily_transaction_heatmap(db: Session, tx_scope) -> list[DailyTransactionHeatmapCell]:
    rows = db.execute(
        select(
            func.date(tx_scope.c.occurred_at).label("bucket_date"),
            extract("hour", tx_scope.c.occurred_at).label("bucket_hour"),
            func.count(tx_scope.c.transaction_id).label("transaction_count"),
        )
        .select_from(tx_scope)
        .group_by(func.date(tx_scope.c.occurred_at), extract("hour", tx_scope.c.occurred_at))
        .order_by(func.date(tx_scope.c.occurred_at).asc(), extract("hour", tx_scope.c.occurred_at).asc())
    ).all()
    return [
        DailyTransactionHeatmapCell(
            date=_to_date(bucket_date),
            hour=int(bucket_hour),
            transaction_count=int(transaction_count),
        )
        for bucket_date, bucket_hour, transaction_count in rows
    ]


def _build_case_resolution_statistics(db: Session, tx_scope) -> CaseResolutionStatistics:
    case_scope = _build_case_scope(tx_scope)
    rows = db.execute(
        select(Case.status, Case.created_at, Case.closed_at)
        .join(case_scope, case_scope.c.case_id == Case.id)
    ).all()
    status_counts = Counter(status for status, _, _ in rows)
    total_cases = len(rows)
    closed_durations = [
        (closed_at - created_at).total_seconds() / 3600
        for _, created_at, closed_at in rows
        if closed_at is not None and created_at is not None and closed_at >= created_at
    ]
    closed_cases = sum(1 for status, _, closed_at in rows if closed_at is not None or status == CaseStatus.CLOSED.value)
    average_resolution_hours = (
        round(sum(closed_durations) / len(closed_durations), 2) if closed_durations else None
    )
    resolution_rate = round((closed_cases / total_cases) * 100, 2) if total_cases else 0.0
    return CaseResolutionStatistics(
        total_cases=total_cases,
        open_cases=sum(status_counts.get(status, 0) for status in OPEN_CASE_STATUSES),
        closed_cases=closed_cases,
        confirmed_fraud_cases=status_counts.get(CaseStatus.CONFIRMED_FRAUD.value, 0),
        pending_external_info_cases=status_counts.get(CaseStatus.PENDING_EXTERNAL_INFO.value, 0),
        average_resolution_hours=average_resolution_hours,
        resolution_rate=resolution_rate,
    )


def _build_top_countries(db: Session, tx_scope) -> dict[str, int]:
    rows = db.execute(
        select(tx_scope.c.location_country, func.count(tx_scope.c.transaction_id))
        .select_from(tx_scope)
        .where(tx_scope.c.location_country.is_not(None))
        .group_by(tx_scope.c.location_country)
        .order_by(func.count(tx_scope.c.transaction_id).desc())
        .limit(5)
    ).all()
    return {str(country): int(count) for country, count in rows if country}


def get_dashboard_analytics(db: Session, *, filters: DashboardFilterParams) -> DashboardAnalyticsResponse:
    applied_filters = _build_applied_filters(filters)
    tx_scope = _build_transaction_scope(applied_filters)

    total_transactions = db.scalar(
        select(func.count(tx_scope.c.transaction_id)).select_from(tx_scope)
    ) or 0

    return DashboardAnalyticsResponse(
        generated_at=datetime.now(timezone.utc),
        filters=applied_filters,
        summary=DashboardSummaryMetrics(total_transactions_ingested=int(total_transactions)),
        alerts_by_severity=_build_alert_severity_breakdown(db, tx_scope),
        alerts_by_status=_build_alert_status_breakdown(db, tx_scope),
        fraud_trend=_build_fraud_trend(db, tx_scope),
        top_risky_wallets=_build_top_risky_wallets(db, tx_scope, top_n=applied_filters.top_n),
        top_risky_devices=_build_top_risky_devices(db, tx_scope, top_n=applied_filters.top_n),
        average_analyst_response_time=_build_average_analyst_response_time(db, tx_scope),
        fraud_loss_prevented_estimate=_build_fraud_loss_prevented_estimate(db, tx_scope),
        daily_transaction_heatmap=_build_daily_transaction_heatmap(db, tx_scope),
        case_resolution_statistics=_build_case_resolution_statistics(db, tx_scope),
    )


def get_dashboard_overview(
    db: Session,
    *,
    filters: DashboardFilterParams | None = None,
) -> DashboardOverviewResponse:
    analytics = get_dashboard_analytics(db, filters=filters or DashboardFilterParams())
    tx_scope = _build_transaction_scope(analytics.filters)
    open_alerts = sum(entry.count for entry in analytics.alerts_by_status if entry.key in {"open", "under_review", "escalated"})
    active_cases = analytics.case_resolution_statistics.open_cases
    suspicious_volume = sum(point.suspicious_volume for point in analytics.fraud_trend)
    return DashboardOverviewResponse(
        metrics=[
            MetricCard(label="Transactions", value=float(analytics.summary.total_transactions_ingested)),
            MetricCard(label="Suspicious Volume", value=round(suspicious_volume, 2)),
            MetricCard(label="Open Alerts", value=float(open_alerts)),
            MetricCard(label="Active Cases", value=float(active_cases)),
        ],
        alert_severity_breakdown={entry.key: entry.count for entry in analytics.alerts_by_severity},
        top_countries=_build_top_countries(db, tx_scope),
    )


def get_fraud_trend_report(db: Session, *, filters: DashboardFilterParams) -> FraudTrendResponse:
    applied_filters = _build_applied_filters(filters)
    tx_scope = _build_transaction_scope(applied_filters)
    return FraudTrendResponse(
        generated_at=datetime.now(timezone.utc),
        filters=applied_filters,
        points=_build_fraud_trend(db, tx_scope),
    )


def get_daily_transaction_heatmap_report(
    db: Session,
    *,
    filters: DashboardFilterParams,
) -> DailyTransactionHeatmapResponse:
    applied_filters = _build_applied_filters(filters)
    tx_scope = _build_transaction_scope(applied_filters)
    return DailyTransactionHeatmapResponse(
        generated_at=datetime.now(timezone.utc),
        filters=applied_filters,
        cells=_build_daily_transaction_heatmap(db, tx_scope),
    )


def create_daily_report_job(
    db: Session,
    *,
    payload: DailyReportGenerationRequest,
    requested_by_user_id: str | None,
) -> GeneratedReport:
    filters = _build_daily_report_filters(payload)
    report = GeneratedReport(
        report_type=GeneratedReportType.DAILY_DASHBOARD.value,
        status=GeneratedReportStatus.QUEUED.value,
        requested_by_user_id=requested_by_user_id,
        generated_for_date=payload.generated_for_date or (datetime.now(timezone.utc).date() - timedelta(days=1)),
        provider=payload.provider,
        channel=payload.channel,
        filters=filters.model_dump(mode="json"),
    )
    db.add(report)
    db.flush()
    return report


def get_generated_report(db: Session, *, report_id: str) -> GeneratedReportResponse:
    report = db.scalar(select(GeneratedReport).where(GeneratedReport.id == report_id))
    if report is None:
        raise APIError(status_code=404, code="generated_report_not_found", message="Generated report was not found")
    return _serialize_generated_report(report)


def list_generated_reports(
    db: Session,
    *,
    params: PageParams,
    status: str | None = None,
    report_type: str | None = None,
) -> Page[GeneratedReportResponse]:
    filters = []
    if status:
        filters.append(GeneratedReport.status == status)
    if report_type:
        filters.append(GeneratedReport.report_type == report_type)

    query = (
        select(GeneratedReport)
        .where(*filters)
        .order_by(GeneratedReport.created_at.desc(), GeneratedReport.id.desc())
    )
    records = db.scalars(query.offset(params.offset).limit(params.page_size)).all()
    total_items = db.scalar(select(func.count()).select_from(GeneratedReport).where(*filters)) or 0
    return build_page(
        items=[_serialize_generated_report(record) for record in records],
        total_items=total_items,
        params=params,
    )


def generate_daily_report_artifact(db: Session, *, report_id: str) -> GeneratedReportResponse:
    report = db.scalar(select(GeneratedReport).where(GeneratedReport.id == report_id))
    if report is None:
        raise APIError(status_code=404, code="generated_report_not_found", message="Generated report was not found")

    report.status = GeneratedReportStatus.PROCESSING.value
    report.started_at = datetime.now(timezone.utc)
    report.error_message = None
    db.flush()

    filters = DashboardFilterParams.model_validate(report.filters)
    analytics = get_dashboard_analytics(db, filters=filters)
    report.artifact_payload = analytics.model_dump(mode="json")
    report.status = GeneratedReportStatus.COMPLETED.value
    report.completed_at = datetime.now(timezone.utc)
    db.flush()
    return _serialize_generated_report(report)

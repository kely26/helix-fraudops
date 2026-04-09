import json

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from app.core.dependencies import CurrentUser, DatabaseSession, require_permissions, require_roles
from app.core.pagination import Page, PageParams
from app.modules.reports.schemas import (
    DailyTransactionHeatmapResponse,
    DailyReportGenerationRequest,
    DashboardAnalyticsResponse,
    DashboardFilterParams,
    DashboardOverviewResponse,
    FraudTrendResponse,
    GeneratedReportResponse,
    ReportGenerationAcceptedResponse,
)
from app.modules.reports.service import (
    create_daily_report_job,
    get_daily_transaction_heatmap_report,
    get_dashboard_analytics,
    get_dashboard_overview,
    get_fraud_trend_report,
    get_generated_report,
    list_generated_reports,
)
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode
from app.worker.jobs.reports import enqueue_daily_report_generation

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/overview", response_model=DashboardOverviewResponse)
def overview(
    db: DatabaseSession,
    filters: DashboardFilterParams = Depends(),
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    return get_dashboard_overview(db, filters=filters)


@router.get("/dashboard", response_model=DashboardAnalyticsResponse)
def dashboard(
    db: DatabaseSession,
    filters: DashboardFilterParams = Depends(),
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    return get_dashboard_analytics(db, filters=filters)


@router.get("/dashboard/trend", response_model=FraudTrendResponse)
def dashboard_trend(
    db: DatabaseSession,
    filters: DashboardFilterParams = Depends(),
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    return get_fraud_trend_report(db, filters=filters)


@router.get("/dashboard/heatmap", response_model=DailyTransactionHeatmapResponse)
def dashboard_heatmap(
    db: DatabaseSession,
    filters: DashboardFilterParams = Depends(),
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    return get_daily_transaction_heatmap_report(db, filters=filters)


@router.post("/daily/generate", response_model=ReportGenerationAcceptedResponse, status_code=202)
def generate_daily_report(
    payload: DailyReportGenerationRequest,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    report = create_daily_report_job(db, payload=payload, requested_by_user_id=user.id)
    db.commit()
    db.refresh(report)
    job = enqueue_daily_report_generation(report.id)
    return ReportGenerationAcceptedResponse(job=job, report=GeneratedReportResponse.model_validate(report))


@router.get("/generated/{report_id}", response_model=GeneratedReportResponse)
def get_generated_report_route(
    report_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    return get_generated_report(db, report_id=report_id)


@router.get("/generated", response_model=Page[GeneratedReportResponse])
def list_generated_reports_route(
    db: DatabaseSession,
    params: PageParams = Depends(),
    status: str | None = None,
    report_type: str | None = None,
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    return list_generated_reports(db, params=params, status=status, report_type=report_type)


@router.get("/generated/{report_id}/download")
def download_generated_report_route(
    report_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.REPORTS_READ)),
):
    report = get_generated_report(db, report_id=report_id)
    if not report.artifact_payload:
        return Response(status_code=409, content="Report artifact is not available yet.")

    filename = f"{report.report_type}-{report.generated_for_date or report.id}.json"
    return Response(
        content=json.dumps(report.artifact_payload, indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )

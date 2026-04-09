from fastapi import APIRouter, Depends

from app.core.dependencies import DatabaseSession, require_permissions, require_roles
from app.modules.fraud.intelligence_service import (
    get_fraud_ring_analysis,
    simulate_transaction_assessment,
)
from app.modules.fraud.schemas import (
    FraudRingAnalysisResponse,
    FraudRingFilters,
    FraudSimulationRequest,
    FraudSimulationResponse,
    TransactionRiskExplanationResponse,
)
from app.modules.fraud.service import get_transaction_risk_explanation
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/fraud", tags=["Fraud Intelligence"])


@router.get("/ring-analysis", response_model=FraudRingAnalysisResponse)
def get_ring_analysis(
    db: DatabaseSession,
    filters: FraudRingFilters = Depends(),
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
    return get_fraud_ring_analysis(db, filters=filters)


@router.post("/simulate", response_model=FraudSimulationResponse)
def simulate_transaction(
    payload: FraudSimulationRequest,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.TRANSACTIONS_ASSESS)),
):
    return simulate_transaction_assessment(db, payload=payload)


@router.get("/transactions/{transaction_id}/explanation", response_model=TransactionRiskExplanationResponse)
def get_transaction_explanation(
    transaction_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.TRANSACTIONS_READ)),
):
    return get_transaction_risk_explanation(db, transaction_id)

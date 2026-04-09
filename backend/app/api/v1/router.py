from fastapi import APIRouter

from app.api.v1.routes.health import router as health_router
from app.modules.accounts.api import router as accounts_router
from app.modules.admin.api import router as admin_router
from app.modules.alerts.api import router as alerts_router
from app.modules.audit.api import router as audit_router
from app.modules.auth.api import router as auth_router
from app.modules.cases.api import router as cases_router
from app.modules.customers.api import router as customers_router
from app.modules.fraud.api import router as fraud_router
from app.modules.realtime.api import router as realtime_router
from app.modules.reports.api import router as reports_router
from app.modules.transactions.api import router as transactions_router

v1_router = APIRouter()
v1_router.include_router(health_router)
v1_router.include_router(auth_router)
v1_router.include_router(customers_router)
v1_router.include_router(accounts_router)
v1_router.include_router(transactions_router)
v1_router.include_router(fraud_router)
v1_router.include_router(alerts_router)
v1_router.include_router(cases_router)
v1_router.include_router(reports_router)
v1_router.include_router(realtime_router)
v1_router.include_router(audit_router)
v1_router.include_router(admin_router)

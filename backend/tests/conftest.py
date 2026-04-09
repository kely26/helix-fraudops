import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

TEST_DATABASE_PATH = Path(f"./helix_test_{os.getpid()}.db")

os.environ.setdefault("DATABASE_URL", f"sqlite:///{TEST_DATABASE_PATH}")
os.environ.setdefault("ASYNC_TASKS_EAGER", "true")
os.environ.setdefault("JWT_ACCESS_SECRET", "test_access_secret_value_at_least_32_chars_long")
os.environ.setdefault("JWT_REFRESH_SECRET", "test_refresh_secret_value_at_least_32_chars_long")

from app.core.dependencies import get_db_session
from app.core.middleware import AUTH_RATE_LIMIT_BUCKETS
from app.db.base import Base
from app.main import app
from app.modules.accounts import models as accounts_models  # noqa: F401
from app.modules.admin import models as admin_models  # noqa: F401
from app.modules.alerts import models as alerts_models  # noqa: F401
from app.modules.audit import models as audit_models  # noqa: F401
from app.modules.auth import models as auth_models  # noqa: F401
from app.modules.blacklists import models as blacklists_models  # noqa: F401
from app.modules.cases import models as cases_models  # noqa: F401
from app.modules.customers import models as customers_models  # noqa: F401
from app.modules.devices import models as devices_models  # noqa: F401
from app.modules.fraud import models as fraud_models  # noqa: F401
from app.modules.notifications import models as notifications_models  # noqa: F401
from app.modules.reports import models as reports_models  # noqa: F401
from app.modules.transactions import models as transactions_models  # noqa: F401
from app.modules.transactions.models import Transaction
from app.modules.users.models import User
from app.modules.accounts.models import WalletAccount
from app.modules.users import models as users_models  # noqa: F401
from app.db.seed import seed_database
from tests.fixtures.builders import get_transaction_by_external_id, get_user_by_email, get_wallet_by_customer_ref

test_engine = create_engine(f"sqlite:///{TEST_DATABASE_PATH}", future=True)
TestingSessionLocal = sessionmaker(bind=test_engine, class_=Session, autoflush=False, autocommit=False, expire_on_commit=False)


def override_get_db() -> Generator[Session, None, None]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


app.dependency_overrides[get_db_session] = override_get_db


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    AUTH_RATE_LIMIT_BUCKETS.clear()
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    with TestingSessionLocal() as session:
        seed_database(session)
    yield


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def db_session_factory():
    return TestingSessionLocal


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def seeded_users(db_session: Session) -> dict[str, User]:
    return {
        "admin": get_user_by_email(db_session, "admin@helix.example.com"),
        "analyst": get_user_by_email(db_session, "analyst@helix.example.com"),
        "investigator": get_user_by_email(db_session, "investigator@helix.example.com"),
        "viewer": get_user_by_email(db_session, "viewer@helix.example.com"),
    }


@pytest.fixture
def seeded_wallet_accounts(db_session: Session) -> dict[str, WalletAccount]:
    return {
        "customer_1001": get_wallet_by_customer_ref(db_session, "CUST-1001"),
        "customer_1002": get_wallet_by_customer_ref(db_session, "CUST-1002"),
        "customer_1003": get_wallet_by_customer_ref(db_session, "CUST-1003"),
        "customer_1004": get_wallet_by_customer_ref(db_session, "CUST-1004"),
        "customer_1005": get_wallet_by_customer_ref(db_session, "CUST-1005"),
    }


@pytest.fixture
def seeded_transactions(db_session: Session) -> dict[str, Transaction]:
    external_ids = ["TX-0001", "TX-0002", "TX-0003", "TX-0004", "TX-0005"]
    return {
        external_transaction_id: get_transaction_by_external_id(db_session, external_transaction_id)
        for external_transaction_id in external_ids
    }


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@helix.example.com", "password": "ChangeMe123!"},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

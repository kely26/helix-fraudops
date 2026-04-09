"""Import all ORM models so SQLAlchemy can register relationships consistently."""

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
from app.modules.users import models as users_models  # noqa: F401

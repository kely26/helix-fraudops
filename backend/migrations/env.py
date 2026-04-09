from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.db.base import Base
from app.db.bootstrap import accounts_models  # noqa: F401
from app.db.bootstrap import admin_models  # noqa: F401
from app.db.bootstrap import alerts_models  # noqa: F401
from app.db.bootstrap import audit_models  # noqa: F401
from app.db.bootstrap import auth_models  # noqa: F401
from app.db.bootstrap import blacklists_models  # noqa: F401
from app.db.bootstrap import cases_models  # noqa: F401
from app.db.bootstrap import customers_models  # noqa: F401
from app.db.bootstrap import devices_models  # noqa: F401
from app.db.bootstrap import fraud_models  # noqa: F401
from app.db.bootstrap import notifications_models  # noqa: F401
from app.db.bootstrap import transactions_models  # noqa: F401
from app.db.bootstrap import users_models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", get_settings().database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

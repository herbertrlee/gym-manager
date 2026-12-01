from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from gym_manager.config import Settings
from gym_manager.db import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import model modules here as they're added, so autogenerate can see them.
target_metadata = Base.metadata

# The DB URL comes from app settings (GYM_DATABASE_URL), not alembic.ini, so
# there's one source of truth. Tests override it via config.set_main_option.
database_url = config.get_main_option("sqlalchemy.url") or Settings().database_url


def run_migrations_offline() -> None:
    """Emit SQL to stdout instead of running it (`alembic upgrade head --sql`)."""
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

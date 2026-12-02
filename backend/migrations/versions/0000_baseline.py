"""Baseline: empty root of the migration chain.

This is the only migration with a hardcoded ``down_revision``. Every later
migration is chained after it from git history (see
``gym_manager/migration_chain.py``), which needs at least one static
migration to anchor the chain. Don't add schema changes here.
"""

revision: str = "0000_baseline"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

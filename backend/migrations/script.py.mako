"""${message}

Revision ID: ${up_revision}
Create Date: ${create_date}

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from gym_manager.migration_chain import get_down_revision
${imports if imports else ""}

revision: str = ${repr(up_revision)}
# Derived from git history, not hardcoded: see gym_manager/migration_chain.py.
down_revision: str | None = get_down_revision(revision, __file__)
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}

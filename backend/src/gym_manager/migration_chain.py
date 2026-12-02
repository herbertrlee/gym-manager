"""Git-history-based Alembic chaining, via alembic-git-revisions.

Migrations don't hardcode ``down_revision``. Instead, they're chained in the
order their files were first committed (``git log --topo-order``), after the
last static migration (the baseline). Parallel branches that each add a
migration therefore never produce multiple Alembic heads.
"""

from pathlib import Path

import alembic_git_revisions as agr
from alembic_git_revisions import build_chain


def get_down_revision(revision: str, migration_file: str) -> str:
    """Return the git-derived ``down_revision`` for a migration.

    Call as ``get_down_revision(revision, __file__)`` from a migration. The
    name must stay ``get_down_revision``: the library classifies a migration as
    git-chained by spotting a call with that name in the file's source.
    """
    versions_dir = Path(migration_file).absolute().parent
    try:
        return agr.get_down_revision(revision, versions_dir)
    except ValueError:
        # `build_chain` is cached per process. `alembic revision` loads the
        # existing migrations (building the cache) and then imports the
        # brand-new file, whose revision isn't in that stale cache yet.
        # Rebuild once. A second failure is a real error and propagates.
        build_chain.cache_clear()
        return agr.get_down_revision(revision, versions_dir)

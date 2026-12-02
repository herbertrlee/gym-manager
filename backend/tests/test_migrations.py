from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def test_single_migration_head() -> None:
    # Migrations are chained from git history, so parallel branches should
    # never produce a fork. Fail loudly if one ever slips through.
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1


def test_chain_starts_at_baseline() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert script.get_bases() == ["0000_baseline"]

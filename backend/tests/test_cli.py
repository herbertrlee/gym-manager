import json
from pathlib import Path

from typer.testing import CliRunner

from gym_manager.cli import app


def test_openapi_writes_spec(tmp_path: Path) -> None:
    out = tmp_path / "openapi.json"
    result = CliRunner().invoke(app, ["openapi", str(out)])
    assert result.exit_code == 0, result.output
    spec = json.loads(out.read_text())
    assert spec["info"]["title"] == "Gym Manager API"
    assert "/api/health" in spec["paths"]

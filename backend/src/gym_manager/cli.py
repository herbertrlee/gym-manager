"""Developer and ops commands: `uv run gym-manager --help`."""

import json
from pathlib import Path
from typing import Annotated

import typer

from gym_manager.main import create_app

app = typer.Typer(no_args_is_help=True, help="Gym Manager developer and ops commands.")


@app.callback()
def _root() -> None:
    # An explicit callback keeps Typer in subcommand mode even while there's
    # only one command, so `gym-manager openapi ...` stays stable as we add more.
    pass


@app.command()
def openapi(
    output: Annotated[Path, typer.Argument(help="File to write the OpenAPI spec to.")],
) -> None:
    """Write the API's OpenAPI spec as JSON.

    The frontend generates its typed client from this file. CI regenerates it
    and fails if the committed copy is stale.
    """
    spec = create_app().openapi()
    output.write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n")
    typer.echo(f"Wrote {output}")

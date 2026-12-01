"""Write the OpenAPI spec to a file: `python -m gym_manager.export_openapi <path>`.

The frontend generates its typed API client from this file. CI regenerates it
and fails if the committed copy is stale.
"""

import json
import sys
from pathlib import Path

from gym_manager.main import create_app


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python -m gym_manager.export_openapi <output-path>")
    spec = create_app().openapi()
    Path(sys.argv[1]).write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

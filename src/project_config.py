"""Load project settings and resolve their paths relative to the repository root."""

import json
from pathlib import Path


def load_project_config(start_directory=None):
    """Return the project root, parsed settings, and resolved configured paths."""
    current = Path(start_directory or Path.cwd()).resolve()
    candidates = (current, *current.parents)

    for candidate in candidates:
        config_path = candidate / "config" / "config.yaml"
        if config_path.is_file():
            config = json.loads(config_path.read_text(encoding="utf-8"))
            paths = {
                name: candidate / relative_path
                for name, relative_path in config["paths"].items()
            }
            return candidate, config, paths

    raise FileNotFoundError(
        f"config/config.yaml was not found from the current directory: {current}"
    )

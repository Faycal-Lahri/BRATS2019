"""Load project settings and resolve their paths relative to the repository root."""

import json
from pathlib import Path


def load_project_config(start_directory=None):
    """Return the project root, parsed settings, and resolved configured paths."""
    current = Path(start_directory or Path.cwd()).resolve()
    candidates = (current, *current.parents)

    for candidate in candidates:
        for rel in (Path("BRATS2019_Project") / "config" / "config.yaml", Path("config") / "config.yaml"):
            config_path = candidate / rel
            if config_path.is_file():
                repo_root = candidate.parent if rel == Path("config") / "config.yaml" and candidate.name == "BRATS2019_Project" else candidate
                config = json.loads(config_path.read_text(encoding="utf-8"))
                paths = {
                    name: repo_root / relative_path
                    for name, relative_path in config["paths"].items()
                }
                return repo_root, config, paths

    raise FileNotFoundError(
        f"config/config.yaml was not found from the current directory: {current}"
    )

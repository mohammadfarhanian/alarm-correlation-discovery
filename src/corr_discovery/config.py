from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    pass


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file) or {}

    required = {
        "identifiers",
        "interval_frequency",
        "minimum_support",
        "output_columns",
    }
    missing = sorted(required.difference(config))
    if missing:
        raise ConfigError(f"Missing required config keys: {', '.join(missing)}")

    if not config["identifiers"]:
        raise ConfigError("At least one identifier column is required")

    minimum_support = config["minimum_support"]
    if not 0 <= minimum_support <= 1:
        raise ConfigError("minimum_support must be between 0 and 1")

    return config

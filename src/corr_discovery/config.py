from math import isfinite
from pathlib import Path
from typing import Any

import yaml
from pandas.tseries.frequencies import to_offset


class ConfigError(ValueError):
    pass


def _number(value: Any, name: str) -> float | int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{name} must be a finite number")
    try:
        finite = isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise ConfigError(f"{name} must be a finite number")
    return value


def _validate_sections(config: dict[str, Any]) -> None:
    for section in (
        "filters",
        "preprocessing",
        "community_detection",
        "spectral_clustering",
    ):
        value = config.get(section)
        if value is not None and not isinstance(value, dict):
            raise ConfigError(f"{section} must be a mapping or null")

    preprocessing = config.get("preprocessing") or {}
    for key in (
        "lookback_days",
        "minimum_duration_seconds",
        "maximum_duration_minutes",
        "minimum_identifier_occurrences",
    ):
        if key in preprocessing:
            _number(preprocessing[key], f"preprocessing.{key}")

    community = config.get("community_detection") or {}
    lower = _number(community.get("resolution_min", 0.1), "resolution_min")
    upper = _number(community.get("resolution_max", 2.0), "resolution_max")
    step = _number(community.get("resolution_step", 0.1), "resolution_step")
    _number(community.get("modularity_threshold", 0.3), "modularity_threshold")
    if step <= 0 or upper < lower:
        raise ConfigError("resolution_step must be positive and min <= max")

    spectral = config.get("spectral_clustering") or {}
    for key in ("maximum_components", "maximum_clusters"):
        if key in spectral and (
            isinstance(spectral[key], bool) or not isinstance(spectral[key], int)
        ):
            raise ConfigError(f"spectral_clustering.{key} must be an integer")
    for section, settings in (
        ("community_detection", community),
        ("spectral_clustering", spectral),
    ):
        seed = settings.get("random_seed")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
            raise ConfigError(f"{section}.random_seed must be an integer or null")


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    try:
        with config_path.open(encoding="utf-8") as file:
            config = yaml.safe_load(file)
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML in {config_path.name}") from exc
    if config is None:
        config = {}
    if not isinstance(config, dict):
        raise ConfigError("Configuration must be a mapping")

    required = {
        "identifiers",
        "interval_frequency",
        "minimum_support",
        "output_columns",
    }
    missing = sorted(required.difference(config))
    if missing:
        raise ConfigError(f"Missing required config keys: {', '.join(missing)}")

    for key in ("identifiers", "output_columns"):
        columns = config[key]
        if not isinstance(columns, list) or not all(
            isinstance(column, str) and column.strip() for column in columns
        ):
            raise ConfigError(f"{key} must be a list of non-empty column names")
    if not config["identifiers"]:
        raise ConfigError("At least one identifier column is required")

    minimum_support = _number(config["minimum_support"], "minimum_support")
    if not 0 <= minimum_support <= 1:
        raise ConfigError("minimum_support must be between 0 and 1")

    frequency = config["interval_frequency"]
    try:
        if not isinstance(frequency, str) or to_offset(frequency).nanos <= 0:
            raise ValueError("Not a positive fixed frequency")
    except (ValueError, TypeError, OverflowError) as exc:
        raise ConfigError(
            "interval_frequency must be a positive fixed frequency"
        ) from exc

    _validate_sections(config)
    return config

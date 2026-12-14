import pytest
import yaml

from corr_discovery.config import ConfigError, load_config

BASE = {
    "identifiers": ["name"],
    "output_columns": ["name"],
    "interval_frequency": "30s",
    "minimum_support": 0.005,
}


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("identifiers", "name", "identifiers"),
        ("identifiers", [None], "identifiers"),
        ("output_columns", "name", "output_columns"),
        ("minimum_support", True, "minimum_support"),
        ("minimum_support", "0.1", "minimum_support"),
        ("minimum_support", float("nan"), "minimum_support"),
        ("interval_frequency", "0s", "interval_frequency"),
        ("interval_frequency", "-30s", "interval_frequency"),
        ("interval_frequency", "ME", "interval_frequency"),
        ("interval_frequency", None, "interval_frequency"),
        ("filters", ["name"], "filters"),
        ("preprocessing", {"lookback_days": "10"}, "lookback_days"),
        ("community_detection", {"resolution_step": 0}, "resolution_step"),
        ("community_detection", {"resolution_min": 3}, "resolution_step"),
        ("spectral_clustering", {"maximum_clusters": 2.5}, "maximum_clusters"),
        ("spectral_clustering", {"random_seed": "42"}, "random_seed"),
    ],
)
def test_invalid_config_values(tmp_path, key, value, message):
    path = tmp_path / "config.yml"
    path.write_text(yaml.safe_dump({**BASE, key: value}))
    with pytest.raises(ConfigError, match=message):
        load_config(path)


@pytest.mark.parametrize("content", ["[a, b]", "identifiers: ["])
def test_invalid_yaml_or_root(tmp_path, content):
    path = tmp_path / "config.yml"
    path.write_text(content)
    with pytest.raises(ConfigError):
        load_config(path)


def test_legacy_settings_are_not_normalized(tmp_path):
    config = {
        **BASE,
        "preprocessing": {"minimum_identifier_occurrences": 1},
        "spectral_clustering": {"maximum_clusters": 1, "maximum_components": 1},
        "community_detection": {"random_seed": None},
        "custom": {"unknown": "retained"},
    }
    path = tmp_path / "config.yml"
    path.write_text(yaml.safe_dump(config))
    assert load_config(path) == config

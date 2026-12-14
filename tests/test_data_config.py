import pandas as pd
import pytest

from corr_discovery.config import ConfigError, load_config
from corr_discovery.data import apply_filters, load_alarm_data


def test_csv_excel_and_sorted_directory(tmp_path):
    frame = pd.DataFrame({"name": ["A", "B"], "value": [1, 2]})
    frame.to_csv(tmp_path / "a.csv", index=False)
    frame.to_excel(tmp_path / "b.xlsx", index=False)
    (tmp_path / "~$ignored.xlsx").write_text("not a workbook")
    (tmp_path / "ignored.txt").write_text("ignored")
    pd.testing.assert_frame_equal(load_alarm_data(tmp_path / "a.csv"), frame)
    pd.testing.assert_frame_equal(load_alarm_data(tmp_path / "b.xlsx"), frame)
    pd.testing.assert_frame_equal(
        load_alarm_data(tmp_path), pd.concat([frame, frame], ignore_index=True)
    )


def test_invalid_input_paths(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_alarm_data(tmp_path / "missing.csv")
    with pytest.raises(FileNotFoundError, match="No CSV"):
        load_alarm_data(tmp_path)
    path = tmp_path / "unsupported.txt"
    path.write_text("test")
    with pytest.raises(ValueError, match="Unsupported"):
        load_alarm_data(path)


def test_empty_csv(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("")
    with pytest.raises(pd.errors.EmptyDataError):
        load_alarm_data(path)
    path.write_text("name,value\n")
    assert load_alarm_data(path).empty


@pytest.mark.parametrize(
    ("operator", "value", "expected"),
    [
        ("eq", 2, [2]),
        ("neq", 2, [1, 3]),
        ("lt", 2, [1]),
        ("lte", 2, [1, 2]),
        ("gt", 2, [3]),
        ("gte", 2, [2, 3]),
        ("in", [1, 3], [1, 3]),
        ("notin", [1, 3], [2]),
    ],
)
def test_filter_operators(operator, value, expected):
    frame = pd.DataFrame({"x": [1, 2, 3]})
    assert apply_filters(frame, {"x": {operator: value}}).x.tolist() == expected
    assert frame.x.tolist() == [1, 2, 3]


def test_filter_combinations_and_errors():
    frame = pd.DataFrame({"x": [1, 2, 3], "site": ["A", "A", "B"]})
    assert apply_filters(frame, {"site": "A", "x": {"gt": 1}}).x.tolist() == [2]
    assert apply_filters(frame, None).equals(frame)
    with pytest.raises(ValueError, match="Filter column"):
        apply_filters(frame, {"missing": 1})
    with pytest.raises(ValueError, match="Unsupported filter"):
        apply_filters(frame, {"x": {"bad": 1}})


@pytest.mark.parametrize("support", [-0.1, 1.1])
def test_config_support_range(tmp_path, support):
    path = tmp_path / "config.yml"
    path.write_text(
        "identifiers: [name]\ninterval_frequency: 30s\n"
        f"minimum_support: {support}\noutput_columns: [name]\n"
    )
    with pytest.raises(ConfigError, match="minimum_support"):
        load_config(path)


def test_config_missing_keys(tmp_path):
    path = tmp_path / "config.yml"
    path.write_text("identifiers: [name]\n")
    with pytest.raises(ConfigError, match="Missing required"):
        load_config(path)

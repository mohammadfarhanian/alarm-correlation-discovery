import pandas as pd
import pytest
from openpyxl import load_workbook

from corr_discovery.reporting import build_alarm_report, save_reports
from corr_discovery.schema import CREATED_AT, ENCODED_ID


def test_legacy_event_threshold_counts_and_coverage():
    start = pd.Timestamp("2025-01-01T00:00:00Z")
    data = pd.DataFrame(
        {
            CREATED_AT: [start + pd.Timedelta(seconds=s) for s in (0, 1800, 3601)],
            ENCODED_ID: [0, 1, 0],
            "name": ["A", "B", "A"],
        }
    )
    alarms, events, _ = build_alarm_report(data, {0, 1}, {"output_columns": ["name"]})
    assert alarms.set_index("name").Occurrences.to_dict() == {"A": 2, "B": 1}
    assert events["Pattern Coverage (%)"].tolist() == [100, 50]
    assert events.End.iloc[0] == start.tz_localize(None) + pd.Timedelta(minutes=30)
    assert events.Start.dt.tz is None


def test_empty_reports(tmp_path):
    assert save_reports(pd.DataFrame(), [], {}, tmp_path) == []
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "text", ["=1+1", "{=1+1}", "+1", "-1", "@name", "https://example.com", "00123"]
)
def test_formula_like_text_is_not_executable(tmp_path, text):
    data = pd.DataFrame(
        {
            CREATED_AT: [pd.Timestamp("2025-01-01T00:00:00Z")],
            ENCODED_ID: [0],
            "name": [text],
        }
    )
    (path,) = save_reports(
        data, [{0}], {"output_columns": ["name"], "note": text}, tmp_path
    )
    workbook = load_workbook(path, data_only=False)
    try:
        for cell in (workbook["alarms"]["A2"], workbook["config"]["C3"]):
            assert cell.value == text
            assert cell.data_type == "s"
            assert cell.hyperlink is None
        assert workbook["alarms"]["B2"].value == 1
        assert workbook["alarms"]["B2"].data_type == "n"
        assert workbook["events"]["C2"].value == 100
    finally:
        workbook.close()

import pandas as pd
import pytest

from corr_discovery.preprocessing import prepare_alarm_data
from corr_discovery.schema import (
    ALERT_ID,
    CLEARED_AT,
    CREATED_AT,
    DURATION_SECONDS,
    ENCODED_ID,
    UPDATED_AT,
)


def row(alert, start, end, updated=None, name="A", site="X"):
    return {
        ALERT_ID: alert,
        CREATED_AT: start,
        CLEARED_AT: end,
        UPDATED_AT: updated if updated is not None else start,
        "name": name,
        "site": site,
    }


def prepare(rows, **settings):
    options = {"minimum_identifier_occurrences": 1, **settings}
    return prepare_alarm_data(pd.DataFrame(rows), ["name", "site"], options)


def ts(seconds):
    return (
        pd.Timestamp("2025-01-01T00:00:00Z") + pd.Timedelta(seconds=seconds)
    ).isoformat()


def test_utc_normalization_and_invalid_created():
    frame, encoder = prepare(
        [
            row("a", "2025-01-01T01:00:00+01:00", "2025-01-01T01:01:00+01:00"),
            row("bad", "invalid", ts(60)),
            row("missing", ts(0), ts(60), name=None),
        ]
    )
    assert frame[ALERT_ID].tolist() == ["a"]
    assert frame[CREATED_AT].iloc[0] == pd.Timestamp(ts(0))
    assert str(frame[CREATED_AT].dt.tz) == "UTC"
    assert encoder == {("A", "X"): 0}


def test_duplicate_keeps_latest_update():
    frame, _ = prepare(
        [
            row("a", ts(0), ts(60), ts(60), name="old"),
            row("a", ts(0), ts(120), ts(120), name="new"),
        ]
    )
    assert frame.name.tolist() == ["new"]
    assert frame[DURATION_SECONDS].tolist() == [120]


def test_clear_imputation_and_duration_boundaries():
    frame, _ = prepare(
        [
            row("short", ts(0), ts(4)),
            row("exact", ts(0), ts(5)),
            row("long", ts(0), ts(3600)),
            row("normal", ts(0), ts(100)),
            row("missing", ts(0), None),
        ]
    )
    durations = frame.set_index(ALERT_ID)[DURATION_SECONDS].to_dict()
    # The 75th percentile is computed before minimum-duration filtering.
    assert durations == {"exact": 5, "long": 1800, "normal": 100, "missing": 975}


def test_all_missing_clear_times_fallback():
    frame, _ = prepare([row("a", ts(0), None)])
    assert frame[DURATION_SECONDS].tolist() == [300]


def test_lookback_uses_clear_time_strictly_after_cutoff():
    latest = 86400 * 10
    frame, _ = prepare(
        [
            row("at", ts(-60), ts(0)),
            row("after", ts(-60), ts(1)),
            row("latest", ts(latest), ts(latest + 60), ts(latest)),
        ]
    )
    assert set(frame[ALERT_ID]) == {"after", "latest"}


def test_legacy_rare_filter_counts_columns_not_tuples():
    frame, encoder = prepare(
        [
            row("a", ts(0), ts(60), name="A", site="X"),
            row("b", ts(0), ts(60), name="A", site="Y"),
            row("c", ts(0), ts(60), name="B", site="X"),
            row("d", ts(0), ts(60), name="B", site="Y"),
            row("e", ts(0), ts(60), name="rare", site="X"),
        ],
        minimum_identifier_occurrences=2,
    )
    assert set(frame[ALERT_ID]) == {"a", "b", "c", "d"}
    assert set(encoder) == {("A", "X"), ("A", "Y"), ("B", "X"), ("B", "Y")}
    assert frame[ENCODED_ID].nunique() == 4


def test_missing_columns_and_no_remaining_rows():
    with pytest.raises(ValueError, match="Missing required columns"):
        prepare_alarm_data(pd.DataFrame(), ["name"])
    with pytest.raises(ValueError, match="No alarm records remain"):
        prepare([row("a", ts(0), ts(1))])

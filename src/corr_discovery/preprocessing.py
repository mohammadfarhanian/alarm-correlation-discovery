import logging
from collections.abc import Sequence

import pandas as pd

from corr_discovery.schema import (
    ALERT_ID,
    CLEARED_AT,
    CREATED_AT,
    DURATION_SECONDS,
    ENCODED_ID,
    REQUIRED_TIME_COLUMNS,
    UPDATED_AT,
)

logger = logging.getLogger(__name__)


def prepare_alarm_data(
    data: pd.DataFrame,
    identifiers: Sequence[str],
    settings: dict | None = None,
) -> tuple[pd.DataFrame, dict[tuple, int]]:
    settings = settings or {}
    frame = data.copy()

    _validate_columns(frame, [*REQUIRED_TIME_COLUMNS, *identifiers])
    _parse_timestamps(frame)

    frame = frame.dropna(subset=[ALERT_ID, CREATED_AT, UPDATED_AT, *identifiers])
    frame = frame.sort_values([CREATED_AT, UPDATED_AT])
    frame = frame.drop_duplicates(ALERT_ID, keep="last")

    maximum_duration = pd.Timedelta(
        minutes=settings.get("maximum_duration_minutes", 30)
    )
    _fill_missing_clear_times(frame, maximum_duration)
    frame[CLEARED_AT] = frame[[CLEARED_AT, CREATED_AT]].apply(
        lambda row: min(row[CLEARED_AT], row[CREATED_AT] + maximum_duration), axis=1
    )

    frame[DURATION_SECONDS] = (frame[CLEARED_AT] - frame[CREATED_AT]).dt.total_seconds()
    minimum_duration = settings.get("minimum_duration_seconds", 5)
    frame = frame.loc[frame[DURATION_SECONDS] >= minimum_duration].copy()

    lookback_days = settings.get("lookback_days", 10)
    latest_update = frame[UPDATED_AT].max()
    if pd.notna(latest_update):
        cutoff = latest_update - pd.Timedelta(days=lookback_days)
        frame = frame.loc[frame[CLEARED_AT] > cutoff].copy()

    minimum_occurrences = settings.get("minimum_identifier_occurrences", 2)
    frame = _drop_rare_identifiers(frame, identifiers, minimum_occurrences)
    if frame.empty:
        raise ValueError("No alarm records remain after preprocessing")

    frame = frame.sort_values([CREATED_AT, *identifiers]).reset_index(drop=True)
    frame, encoder = _encode_identifiers(frame, identifiers)

    logger.info(
        "Prepared %d alarm records and %d unique alarm types",
        len(frame),
        len(encoder),
    )
    return frame, encoder


def _validate_columns(data: pd.DataFrame, required_columns: Sequence[str]) -> None:
    missing = [column for column in required_columns if column not in data.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")


def _parse_timestamps(data: pd.DataFrame) -> None:
    for column in (CREATED_AT, UPDATED_AT, CLEARED_AT):
        data[column] = pd.to_datetime(data[column], errors="coerce", utc=True)


def _fill_missing_clear_times(
    data: pd.DataFrame, maximum_duration: pd.Timedelta
) -> None:
    observed = data[CLEARED_AT] - data[CREATED_AT]
    observed = observed.loc[(observed > pd.Timedelta(0)) & observed.notna()]
    fallback = (
        observed.quantile(0.75) if not observed.empty else pd.Timedelta(minutes=5)
    )
    fallback = min(fallback, maximum_duration)

    missing = data[CLEARED_AT].isna()
    data.loc[missing, CLEARED_AT] = data.loc[missing, CREATED_AT] + fallback


def _drop_rare_identifiers(
    data: pd.DataFrame,
    identifiers: Sequence[str],
    minimum_occurrences: int,
) -> pd.DataFrame:
    if minimum_occurrences <= 1:
        return data

    keep = pd.Series(True, index=data.index)
    for column in identifiers:
        counts = data[column].value_counts(dropna=False)
        keep &= data[column].map(counts).ge(minimum_occurrences)
    return data.loc[keep].copy()


def _encode_identifiers(
    data: pd.DataFrame, identifiers: Sequence[str]
) -> tuple[pd.DataFrame, dict[tuple, int]]:
    keys = pd.MultiIndex.from_frame(data[list(identifiers)])
    codes, unique_keys = pd.factorize(keys, sort=False)
    data[ENCODED_ID] = codes

    encoder = {
        tuple(key) if isinstance(key, tuple) else (key,): index
        for index, key in enumerate(unique_keys.tolist())
    }
    return data, encoder

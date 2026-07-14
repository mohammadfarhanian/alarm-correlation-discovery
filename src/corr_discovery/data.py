from pathlib import Path
from typing import Any

import pandas as pd

SUPPORTED_SUFFIXES = {".csv", ".xlsx", ".xls"}


def load_alarm_data(path: str | Path) -> pd.DataFrame:
    source = Path(path)
    files = _find_input_files(source)
    frames = [_read_file(file_path) for file_path in files]
    return pd.concat(frames, ignore_index=True)


def _find_input_files(source: Path) -> list[Path]:
    if source.is_file():
        if source.suffix.lower() not in SUPPORTED_SUFFIXES:
            raise ValueError(f"Unsupported input file: {source.name}")
        return [source]

    if not source.is_dir():
        raise FileNotFoundError(f"Input path does not exist: {source}")

    files = sorted(
        file_path
        for file_path in source.iterdir()
        if file_path.is_file()
        and file_path.suffix.lower() in SUPPORTED_SUFFIXES
        and not file_path.name.startswith("~$")
    )
    if not files:
        raise FileNotFoundError(f"No CSV or Excel files found in {source}")
    return files


def _read_file(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    return pd.read_excel(path)


def apply_filters(data: pd.DataFrame, filters: dict[str, Any] | None) -> pd.DataFrame:
    if not filters:
        return data.copy()

    operations = {
        "eq": lambda series, value: series == value,
        "neq": lambda series, value: series != value,
        "lt": lambda series, value: series < value,
        "lte": lambda series, value: series <= value,
        "gt": lambda series, value: series > value,
        "gte": lambda series, value: series >= value,
        "in": lambda series, value: series.isin(value),
        "notin": lambda series, value: ~series.isin(value),
    }

    mask = pd.Series(True, index=data.index)
    for column, conditions in filters.items():
        if column not in data.columns:
            raise ValueError(f"Filter column not found: {column}")

        if not isinstance(conditions, dict):
            mask &= data[column] == conditions
            continue

        for operation, value in conditions.items():
            if operation not in operations:
                raise ValueError(f"Unsupported filter operation: {operation}")
            mask &= operations[operation](data[column], value)

    return data.loc[mask].copy()

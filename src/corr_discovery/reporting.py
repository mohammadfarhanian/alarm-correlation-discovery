from pathlib import Path
from typing import Any

import pandas as pd

from corr_discovery.schema import CREATED_AT, ENCODED_ID


def build_alarm_report(
    data: pd.DataFrame,
    cluster: set[int],
    config: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    sample = data.loc[data[ENCODED_ID].isin(cluster)].copy()
    sample = sample.sort_values(CREATED_AT).reset_index(drop=True)

    gap_minutes = sample[CREATED_AT].diff().dt.total_seconds().div(60).fillna(0)
    sample["event_number"] = gap_minutes.gt(30).cumsum()

    grouped = sample.groupby("event_number", sort=True)
    event_summary = pd.DataFrame(
        {
            "Start": grouped[CREATED_AT].min(),
            "End": grouped[CREATED_AT].max(),
            "Pattern Coverage (%)": (
                grouped[ENCODED_ID].nunique().div(len(cluster)).mul(100).round(1)
            ),
        }
    ).reset_index(drop=True)
    for column in ("Start", "End"):
        if isinstance(event_summary[column].dtype, pd.DatetimeTZDtype):
            event_summary[column] = event_summary[column].dt.tz_localize(None)

    counts = sample[ENCODED_ID].value_counts()
    sample["Occurrences"] = sample[ENCODED_ID].map(counts)
    alarm_summary = sample.drop_duplicates(ENCODED_ID, keep="first")[
        config["output_columns"] + ["Occurrences"]
    ].reset_index(drop=True)

    return alarm_summary, event_summary, flatten_config(config)


def _write_literal_text(worksheet, row, column, value, cell_format=None):
    # XlsxWriter may interpret array-formula syntax even with formulas disabled.
    if value:
        return worksheet.write_string(row, column, value, cell_format)
    return None  # Preserve normal blank-cell behavior.


def save_reports(
    data: pd.DataFrame,
    clusters: list[set[int]],
    config: dict[str, Any],
    output_directory: str | Path,
) -> list[Path]:
    output_path = Path(output_directory)
    output_path.mkdir(parents=True, exist_ok=True)

    saved = []
    for number, cluster in enumerate(clusters, start=1):
        alarm_summary, event_summary, config_summary = build_alarm_report(
            data, cluster, config
        )
        file_path = output_path / f"alarm_group_{number:03d}.xlsx"
        # Alarm fields and config values are data, not formulas or links.
        with pd.ExcelWriter(
            file_path,
            engine="xlsxwriter",
            engine_kwargs={
                "options": {
                    "strings_to_formulas": False,
                    "strings_to_urls": False,
                }
            },
        ) as writer:
            for sheet_name in ("alarms", "events", "config"):
                worksheet = writer.book.add_worksheet(sheet_name)
                worksheet.add_write_handler(str, _write_literal_text)
            alarm_summary.to_excel(writer, sheet_name="alarms", index=False)
            event_summary.to_excel(writer, sheet_name="events", index=False)
            config_summary.to_excel(writer, sheet_name="config", index=False)
        saved.append(file_path)

    return saved


def flatten_config(config: dict[str, Any]) -> pd.DataFrame:
    rows = []

    def visit(value: Any, path: list[str], section: str) -> None:
        if isinstance(value, dict):
            for key, nested_value in value.items():
                visit(nested_value, [*path, str(key)], section)
        elif isinstance(value, list):
            rows.append(
                {
                    "Section": section,
                    "Key": "__".join(path),
                    "Value": ";".join(map(str, value)),
                }
            )
        else:
            rows.append(
                {
                    "Section": section,
                    "Key": "__".join(path),
                    "Value": value,
                }
            )

    for section, value in config.items():
        visit(value, [], section)

    return pd.DataFrame(rows)

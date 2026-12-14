"""Deterministic fictional alarm scenarios; independent of discovery logic."""

import argparse
import csv
import json
import random
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

COLUMNS = (
    "Alert",
    "Created",
    "Updated",
    "Clear Time",
    "Alert Name",
    "Root Object Class",
    "Root Object Name",
    "Amo Class",
    "Amo Name",
)
START = datetime(2025, 7, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Scenario:
    seed: int = 42
    groups: int = 2
    types_per_group: int = 3
    incidents: int = 12
    objects: int = 2
    spacing_seconds: int = 600
    jitter_seconds: int = 12
    min_duration_seconds: int = 90
    max_duration_seconds: int = 180
    missing_probability: float = 0.0
    missing_clear_probability: float = 0.0
    noise_alarms: int = 0
    noise_types: int = 2
    overlap: bool = False
    exact_boundaries: bool = False

    def __post_init__(self):
        for name in (
            "groups",
            "types_per_group",
            "incidents",
            "objects",
            "spacing_seconds",
            "min_duration_seconds",
            "max_duration_seconds",
            "noise_types",
        ):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("jitter_seconds", "noise_alarms"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if type(self.seed) is not int:
            raise ValueError("seed must be an integer")
        if self.max_duration_seconds < self.min_duration_seconds:
            raise ValueError("max_duration_seconds must be >= min_duration_seconds")
        for name in ("missing_probability", "missing_clear_probability"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be a probability")
            if not 0 <= value <= 1:
                raise ValueError(f"{name} must be between 0 and 1")
        for name in ("overlap", "exact_boundaries"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(f"{name} must be a boolean")


def generate(scenario: Scenario) -> tuple[list[dict], dict]:
    """Return input records and separate planted identifier/occurrence labels."""
    rng = random.Random(scenario.seed)
    rows = []
    labels = []
    planned = []
    skipped = 0
    missing_clear = 0

    def emit(name, obj, group, incident, offset):
        nonlocal missing_clear
        start = START + timedelta(seconds=offset)
        duration = rng.randint(
            scenario.min_duration_seconds, scenario.max_duration_seconds
        )
        clear = start + timedelta(seconds=duration)
        no_clear = rng.random() < scenario.missing_clear_probability
        missing_clear += int(no_clear)
        alert = f"SYN-{len(rows) + 1:08d}"
        rows.append(
            dict(
                zip(
                    COLUMNS,
                    (
                        alert,
                        start.isoformat(),
                        clear.isoformat(),
                        "" if no_clear else clear.isoformat(),
                        name,
                        "Cell",
                        obj,
                        "Synthetic",
                        f"FICTIONAL-{obj}",
                    ),
                    strict=True,
                )
            )
        )
        labels.append(
            {
                "alert_id": alert,
                "identifier": [name, "Cell", obj],
                "group": group,
                "incident": incident,
            }
        )

    for group_index in range(scenario.groups):
        group = f"GROUP-{group_index + 1:03d}"
        obj = f"SYN-CELL-{group_index % scenario.objects + 1:03d}"
        for type_index in range(scenario.types_per_group):
            name = f"SYN-G{group_index + 1:03d}-TYPE-{type_index + 1:03d}"
            planned.append({"identifier": [name, "Cell", obj], "group": group})

    for incident_index in range(scenario.incidents):
        for group_index in range(scenario.groups):
            group = f"GROUP-{group_index + 1:03d}"
            obj = f"SYN-CELL-{group_index % scenario.objects + 1:03d}"
            slot = (
                incident_index
                if scenario.overlap
                else incident_index * scenario.groups + group_index
            )
            anchor = slot * scenario.spacing_seconds
            if scenario.exact_boundaries:
                anchor = (anchor // 30) * 30
            for type_index in range(scenario.types_per_group):
                if rng.random() < scenario.missing_probability:
                    skipped += 1
                    continue
                name = f"SYN-G{group_index + 1:03d}-TYPE-{type_index + 1:03d}"
                if scenario.exact_boundaries and type_index == 0:
                    offset = anchor
                else:
                    offset = anchor + rng.randint(0, scenario.jitter_seconds)
                emit(name, obj, group, f"{group}-I{incident_index + 1:05d}", offset)

    slots = scenario.incidents * (1 if scenario.overlap else scenario.groups)
    horizon = max(1, slots * scenario.spacing_seconds)
    for _ in range(scenario.noise_alarms):
        name = f"SYN-NOISE-{rng.randrange(scenario.noise_types) + 1:03d}"
        obj = f"SYN-CELL-{rng.randrange(scenario.objects) + 1:03d}"
        emit(name, obj, None, None, rng.randrange(horizon))

    rows.sort(key=lambda row: (row["Created"], row["Alert"]))
    labels.sort(key=lambda label: label["alert_id"])
    truth = {
        "schema_version": 1,
        "fictional": True,
        "scenario": asdict(scenario),
        "planned_identifiers": planned,
        "occurrences": labels,
        "counts": {
            "planned_group_occurrences": (
                scenario.groups * scenario.types_per_group * scenario.incidents
            ),
            "omitted_group_occurrences": skipped,
            "noise_occurrences": scenario.noise_alarms,
            "missing_clear_times": missing_clear,
            "records": len(rows),
        },
    }
    return rows, truth


def write_scenario(scenario: Scenario, directory: str | Path) -> tuple[Path, Path]:
    """Write a new directory only. Never overwrite existing fixtures or results."""
    rows, truth = generate(scenario)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    data_path = directory / "alarms.csv"
    truth_path = directory / "ground_truth.json"
    with data_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    truth_path.write_text(
        json.dumps(truth, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return data_path, truth_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    defaults = Scenario()
    for name, value in asdict(defaults).items():
        flag = "--" + name.replace("_", "-")
        if isinstance(value, bool):
            parser.add_argument(flag, action="store_true", default=value)
        else:
            parser.add_argument(flag, type=type(value), default=value)
    arguments = vars(parser.parse_args())
    output = arguments.pop("output")
    try:
        data, truth = write_scenario(Scenario(**arguments), output)
    except (ValueError, FileExistsError, OverflowError) as error:
        parser.error(str(error))
    print(f"Fictional alarm input: {data}")
    print(f"Separate ground truth: {truth}")


if __name__ == "__main__":
    main()

import csv
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from corr_discovery.synthetic import COLUMNS, START, Scenario, generate, write_scenario


def test_seeded_generation_and_schema():
    settings = Scenario(seed=10, groups=3, types_per_group=4, incidents=5, objects=2)
    rows, truth = generate(settings)
    assert (rows, truth) == generate(settings)
    assert (
        rows
        != generate(
            Scenario(seed=11, groups=3, types_per_group=4, incidents=5, objects=2)
        )[0]
    )
    assert len(rows) == 60
    assert len({row["Alert"] for row in rows}) == 60
    assert len(truth["planned_identifiers"]) == 12
    assert len({row["Root Object Name"] for row in rows}) == 2
    assert all(tuple(row) == COLUMNS for row in rows)
    assert all(row["Root Object Class"] == "Cell" for row in rows)
    assert truth["fictional"] is True
    assert {row["Alert"] for row in rows} == {
        item["alert_id"] for item in truth["occurrences"]
    }


def test_missing_noise_and_duration_accounting():
    settings = Scenario(
        seed=5,
        groups=3,
        incidents=20,
        missing_probability=0.4,
        missing_clear_probability=0.3,
        noise_alarms=15,
        min_duration_seconds=40,
        max_duration_seconds=50,
    )
    rows, truth = generate(settings)
    counts = truth["counts"]
    assert 0 < counts["omitted_group_occurrences"] < 180
    assert 0 < counts["missing_clear_times"] < len(rows)
    assert len(rows) == 180 - counts["omitted_group_occurrences"] + 15
    assert counts["missing_clear_times"] == sum(not row["Clear Time"] for row in rows)
    assert sum(item["group"] is None for item in truth["occurrences"]) == 15
    for row in rows:
        duration = datetime.fromisoformat(row["Updated"]) - datetime.fromisoformat(
            row["Created"]
        )
        assert 40 <= duration.total_seconds() <= 50
        if row["Clear Time"]:
            assert row["Clear Time"] == row["Updated"]


def test_all_group_occurrences_missing():
    rows, truth = generate(Scenario(missing_probability=1.0, noise_alarms=2))
    assert len(rows) == 2
    assert truth["counts"]["omitted_group_occurrences"] == 72
    assert all(item["group"] is None for item in truth["occurrences"])


@pytest.mark.parametrize("overlap", [False, True])
def test_overlap_and_exact_boundary_scheduling(overlap):
    rows, _ = generate(
        Scenario(
            groups=2,
            incidents=2,
            jitter_seconds=0,
            spacing_seconds=601,
            exact_boundaries=True,
            overlap=overlap,
        )
    )
    starts = {name: set() for name in ("SYN-G001-TYPE-001", "SYN-G002-TYPE-001")}
    for row in rows:
        if row["Alert Name"] in starts:
            timestamp = datetime.fromisoformat(row["Created"])
            offset = int((timestamp - START).total_seconds())
            assert offset % 30 == 0
            starts[row["Alert Name"]].add(offset)
    first, second = starts.values()
    assert first == {0, 600 if overlap else 1200}
    assert second == (first if overlap else {600, 1800})


@pytest.mark.parametrize(
    "kwargs",
    [
        {"groups": 0},
        {"objects": -1},
        {"missing_probability": 1.1},
        {"missing_clear_probability": float("nan")},
        {"noise_alarms": -1},
        {"min_duration_seconds": 181},
        {"spacing_seconds": 0},
        {"seed": True},
    ],
)
def test_invalid_settings(kwargs):
    with pytest.raises(ValueError):
        Scenario(**kwargs)


def test_file_reproducibility_and_no_overwrite(tmp_path):
    a, a_truth = write_scenario(Scenario(), tmp_path / "a")
    b, b_truth = write_scenario(Scenario(), tmp_path / "b")
    assert a.read_bytes() == b.read_bytes()
    assert a_truth.read_bytes() == b_truth.read_bytes()
    with a.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        assert reader.fieldnames == list(COLUMNS)
        assert len(list(reader)) == 72
    with pytest.raises(FileExistsError):
        write_scenario(Scenario(), a.parent)
    assert a.read_bytes() == b.read_bytes()


def test_cli(tmp_path):
    directory = tmp_path / "example"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "corr_discovery.synthetic",
            "--output",
            str(directory),
            "--groups",
            "2",
            "--incidents",
            "3",
            "--overlap",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Fictional alarm input" in result.stdout
    truth = json.loads((directory / "ground_truth.json").read_text())
    assert truth["scenario"]["overlap"] is True
    assert truth["counts"]["records"] == 18


def test_generated_input_runs_original_pipeline(tmp_path):
    from corr_discovery.config import load_config
    from corr_discovery.data import apply_filters, load_alarm_data
    from corr_discovery.pipeline import discover_correlations
    from corr_discovery.preprocessing import prepare_alarm_data
    from corr_discovery.reporting import save_reports

    path, truth_path = write_scenario(Scenario(), tmp_path / "input")
    config = load_config(Path(__file__).resolve().parents[1] / "configs/example.yml")
    truth = json.loads(truth_path.read_text())
    expected = {}
    for item in truth["planned_identifiers"]:
        expected.setdefault(item["group"], set()).add(tuple(item["identifier"]))
    data = apply_filters(load_alarm_data(path), config.get("filters"))
    data, encoder = prepare_alarm_data(
        data, config["identifiers"], config.get("preprocessing")
    )
    clusters, graph = discover_correlations(data, config, show_progress=False)
    decode = {code: key for key, code in encoder.items()}
    assert {frozenset(decode[code] for code in group) for group in clusters} == {
        frozenset(group) for group in expected.values()
    }
    assert graph.number_of_nodes() == 6
    assert len(save_reports(data, clusters, config, tmp_path / "reports")) == 2

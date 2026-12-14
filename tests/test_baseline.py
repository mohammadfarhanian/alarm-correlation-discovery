import hashlib
import json
import subprocess
import sys

import networkx as nx
from openpyxl import load_workbook

from corr_discovery.config import load_config
from corr_discovery.data import apply_filters, load_alarm_data
from corr_discovery.graph import build_intervals
from corr_discovery.pipeline import discover_correlations
from corr_discovery.preprocessing import prepare_alarm_data
from corr_discovery.reporting import save_reports


def test_original_golden_snapshot(root, tmp_path):
    reference = json.loads((root / "tests/fixtures/legacy_baseline.json").read_text())
    config_path = root / "configs/example.yml"
    sample_path = root / "data/raw/sample_alarms.csv"
    assert reference["source_commit"] == "b2196b49cc1fdccadbac37c1fc2fddf37f8a457f"
    assert (
        hashlib.sha256(config_path.read_bytes()).hexdigest()
        == reference["config_sha256"]
    )
    assert (
        hashlib.sha256(sample_path.read_bytes()).hexdigest()
        == reference["sample_sha256"]
    )
    config = load_config(config_path)
    raw = load_alarm_data(sample_path)
    filtered = apply_filters(raw, config.get("filters"))
    data, encoder = prepare_alarm_data(
        filtered, config["identifiers"], config.get("preprocessing")
    )
    reverse = {int(code): list(map(str, key)) for key, code in encoder.items()}
    intervals, support = build_intervals(
        data, config["interval_frequency"], config["minimum_support"]
    )
    clusters, graph = discover_correlations(data, config, show_progress=False)
    paths = save_reports(data, clusters, config, tmp_path)
    groups = []
    for cluster, path in zip(clusters, paths, strict=True):
        book = load_workbook(path, read_only=True, data_only=False)
        try:
            sheets = {
                sheet.title: [list(row) for row in sheet.values]
                for sheet in book.worksheets
            }
        finally:
            book.close()
        groups.append(
            {
                "members": sorted(reverse[int(node)] for node in cluster),
                "sheets": sheets,
            }
        )
    assigned = set().union(*clusters) if clusters else set()
    actual = {
        "source_commit": reference["source_commit"],
        "config_sha256": reference["config_sha256"],
        "sample_sha256": reference["sample_sha256"],
        "config": config,
        "raw_rows": len(raw),
        "filtered_rows": len(filtered),
        "prepared_rows": len(data),
        "unique_identifiers": len(encoder),
        "interval_count": len(intervals),
        "empty_interval_count": sum(not value for value in intervals.sequences),
        "all_support": sorted(
            (
                {"identifier": reverse[code], "support": float(support.get(code, 0))}
                for code in reverse
            ),
            key=lambda x: x["identifier"],
        ),
        "graph_node_count": graph.number_of_nodes(),
        "graph_edge_count": graph.number_of_edges(),
        "nodes": sorted(
            (
                {"identifier": reverse[int(node)], "support": float(attrs["support"])}
                for node, attrs in graph.nodes(data=True)
            ),
            key=lambda x: x["identifier"],
        ),
        "edges": sorted(
            (
                {
                    "endpoints": sorted([reverse[int(a)], reverse[int(b)]]),
                    "weight": float(attrs["weight"]),
                }
                for a, b, attrs in graph.edges(data=True)
            ),
            key=lambda x: x["endpoints"],
        ),
        "connected_components": sorted(
            sorted(reverse[int(node)] for node in part)
            for part in nx.connected_components(graph)
        ),
        "groups": sorted(groups, key=lambda x: x["members"]),
        "unassigned_identifiers": sorted(
            reverse[code] for code in reverse if code not in assigned
        ),
    }
    actual = json.loads(json.dumps(actual, default=str, allow_nan=False))
    assert actual == reference


def test_cli_smoke(root, tmp_path):
    output = tmp_path / "output"
    logs = tmp_path / "logs"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "corr_discovery",
            "--no-progress",
            "--data-path",
            str(root / "data/raw/sample_alarms.csv"),
            "--config-path",
            str(root / "configs/example.yml"),
            "--output-path",
            str(output),
            "--logs-path",
            str(logs),
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert len(list(output.rglob("*.xlsx"))) == 2
    assert len(list(logs.glob("*.log"))) == 1

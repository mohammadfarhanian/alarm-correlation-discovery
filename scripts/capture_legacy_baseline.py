"""Capture the original pipeline's behavior without modifying the implementation."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

from openpyxl import load_workbook

from corr_discovery.config import load_config
from corr_discovery.data import apply_filters, load_alarm_data
from corr_discovery.graph import build_intervals
from corr_discovery.pipeline import discover_correlations
from corr_discovery.preprocessing import prepare_alarm_data
from corr_discovery.reporting import save_reports

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = "b2196b49cc1fdccadbac37c1fc2fddf37f8a457f"


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if git("rev-parse", "HEAD") != ORIGINAL:
        raise SystemExit("Baseline must be captured at the original commit.")
    if git(
        "status",
        "--porcelain",
        "--untracked-files=all",
        "--",
        "src",
        "configs",
        "data",
        "pyproject.toml",
    ):
        raise SystemExit(
            "Original source, configuration, input or dependencies have local changes."
        )
    target = args.output.resolve()
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise SystemExit(
            "Use a new empty output directory to avoid overwriting evidence."
        )
    config_path = ROOT / "configs/example.yml"
    data_path = ROOT / "data/raw/sample_alarms.csv"
    config = load_config(config_path)
    started = time.perf_counter()
    raw = load_alarm_data(data_path)
    filtered = apply_filters(raw, config.get("filters"))
    data, encoder = prepare_alarm_data(
        filtered, config["identifiers"], config.get("preprocessing")
    )
    prepared_at = time.perf_counter()
    clusters, graph = discover_correlations(data, config, show_progress=False)
    discovered_at = time.perf_counter()
    paths = save_reports(data, clusters, config, target / "workbooks")
    reported_at = time.perf_counter()
    # Separate diagnostic pass; not included in the pipeline runtime.
    intervals, support = build_intervals(
        data, config["interval_frequency"], config["minimum_support"]
    )
    reverse = {int(code): tuple(map(str, key)) for key, code in encoder.items()}
    groups = []
    for cluster, path in zip(clusters, paths, strict=True):
        workbook = load_workbook(path, read_only=True, data_only=False)
        try:
            sheets = {
                sheet.title: [list(row) for row in sheet.values]
                for sheet in workbook.worksheets
            }
        finally:
            workbook.close()
        groups.append(
            {
                "members": sorted(reverse[int(node)] for node in cluster),
                "sheets": sheets,
            }
        )
    groups.sort(key=lambda item: item["members"])
    import networkx as nx

    nodes = sorted(
        (
            {"identifier": reverse[int(node)], "support": float(attrs["support"])}
            for node, attrs in graph.nodes(data=True)
        ),
        key=lambda item: item["identifier"],
    )
    edges = sorted(
        (
            {
                "endpoints": sorted([reverse[int(a)], reverse[int(b)]]),
                "weight": float(attrs["weight"]),
            }
            for a, b, attrs in graph.edges(data=True)
        ),
        key=lambda item: item["endpoints"],
    )
    assigned = set().union(*clusters) if clusters else set()
    snapshot = {
        "source_commit": ORIGINAL,
        "config_sha256": digest(config_path),
        "sample_sha256": digest(data_path),
        "config": config,
        "raw_rows": len(raw),
        "filtered_rows": len(filtered),
        "prepared_rows": len(data),
        "unique_identifiers": len(encoder),
        "interval_count": len(intervals),
        "empty_interval_count": sum(not value for value in intervals["sequences"]),
        "all_support": sorted(
            (
                {"identifier": reverse[code], "support": float(support.get(code, 0))}
                for code in reverse
            ),
            key=lambda item: item["identifier"],
        ),
        "graph_node_count": graph.number_of_nodes(),
        "graph_edge_count": graph.number_of_edges(),
        "connected_components": sorted(
            sorted(reverse[int(node)] for node in part)
            for part in nx.connected_components(graph)
        ),
        "nodes": nodes,
        "edges": edges,
        "groups": groups,
        "unassigned_identifiers": sorted(
            reverse[code] for code in reverse if code not in assigned
        ),
    }
    environment = {
        "python": sys.version,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "packages": {
            name: version(name)
            for name in (
                "pandas",
                "numpy",
                "networkx",
                "scikit-learn",
                "scipy",
                "openpyxl",
                "XlsxWriter",
                "PyYAML",
                "tqdm",
                "threadpoolctl",
            )
        },
        "runtime_seconds": {
            "load_and_prepare": prepared_at - started,
            "discover": discovered_at - prepared_at,
            "report": reported_at - discovered_at,
            "total": reported_at - started,
        },
    }
    for name, payload in (
        ("baseline.json", snapshot),
        ("environment.json", environment),
    ):
        (target / name).write_text(
            json.dumps(payload, indent=2, default=str, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    print(
        json.dumps(
            {
                key: snapshot[key]
                for key in (
                    "raw_rows",
                    "prepared_rows",
                    "unique_identifiers",
                    "interval_count",
                    "empty_interval_count",
                    "graph_node_count",
                    "graph_edge_count",
                    "edges",
                    "connected_components",
                    "unassigned_identifiers",
                )
            },
            indent=2,
        )
    )
    print("Groups and event coverage:")
    for group in groups:
        events = group["sheets"]["events"]
        print(
            json.dumps(
                {
                    "members": group["members"],
                    "events": len(events) - 1,
                    "event_rows": events[1:],
                },
                default=str,
            )
        )
    print(json.dumps(environment, indent=2))
    print(f"Baseline captured: {target}")


if __name__ == "__main__":
    main()

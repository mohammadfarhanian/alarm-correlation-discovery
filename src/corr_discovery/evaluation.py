"""Evaluate fictional scenarios without changing the historical discovery pipeline."""

# ruff: noqa: E501  # SVG literal lines are intentionally kept intact.

import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import tempfile
import time
from collections import Counter
from html import escape
from importlib.metadata import version
from pathlib import Path

import networkx as nx
from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score

IDENTIFIERS = ["Alert Name", "Root Object Class", "Root Object Name"]
COLORS = ("#2563eb", "#0f766e", "#9333ea", "#b45309", "#be123c", "#475569")


def _pairs(n):
    return n * (n - 1) // 2


def score_memberships(planned, observed, clusters):
    """Score all planned and observed identifiers, including noise and omissions.

    planned maps identifier tuples to planted group labels; observed includes noise.
    Missing predictions and independent noise are distinct singleton labels.
    """
    observed = set(observed)
    planned = dict(planned)
    universe = sorted(set(planned) | observed)
    predicted = {}
    for index, cluster in enumerate(clusters):
        for member in cluster:
            if member in predicted or member not in observed:
                raise ValueError("Predictions must partition a subset of observed IDs")
            predicted[member] = index
    truth = {}
    prediction = {}
    for member in universe:
        truth[member] = (
            ("group", planned[member]) if member in planned else ("noise", member)
        )
        prediction[member] = (
            ("cluster", predicted[member])
            if member in predicted
            else ("unassigned", member)
        )
    left = Counter(truth.values())
    right = Counter(prediction.values())
    joint = Counter((truth[x], prediction[x]) for x in universe)
    tp = sum(_pairs(n) for n in joint.values())
    actual = sum(_pairs(n) for n in left.values())
    guessed = sum(_pairs(n) for n in right.values())
    precision = tp / guessed if guessed else None
    recall = tp / actual if actual else None
    f1 = (2 * tp / (actual + guessed)) if actual + guessed else None
    truth_codes = {label: i for i, label in enumerate(left)}
    pred_codes = {label: i for i, label in enumerate(right)}
    a = [truth_codes[truth[x]] for x in universe]
    b = [pred_codes[prediction[x]] for x in universe]
    return {
        "universe_identifiers": len(universe),
        "planned_identifiers": len(planned),
        "observed_identifiers": len(observed),
        "planned_not_observed": len(set(planned) - observed),
        "assigned_planted_identifiers": len(set(planned) & predicted.keys()),
        "planted_assignment_coverage": (
            len(set(planned) & predicted.keys()) / len(planned) if planned else None
        ),
        "noise_identifiers": len(observed - set(planned)),
        "assigned_noise_identifiers": len(predicted.keys() - set(planned)),
        "observed_assignment_coverage": len(predicted) / len(observed)
        if observed
        else None,
        "adjusted_rand_index": float(adjusted_rand_score(a, b))
        if len(a) >= 2
        else None,
        "adjusted_mutual_info": float(adjusted_mutual_info_score(a, b))
        if len(a) >= 2
        else None,
        "pairwise_precision": precision,
        "pairwise_recall": recall,
        "pairwise_f1": f1,
        "true_positive_pairs": tp,
        "false_positive_pairs": guessed - tp,
        "false_negative_pairs": actual - tp,
    }


def read_truth(path, raw, identifiers):
    if identifiers != IDENTIFIERS:
        raise ValueError(
            "Synthetic truth requires the original identifier columns in order"
        )
    truth = json.loads(Path(path).read_text(encoding="utf-8"))
    if truth.get("schema_version") != 1 or truth.get("fictional") is not True:
        raise ValueError("Unsupported ground truth schema")
    planned = {tuple(x["identifier"]): x["group"] for x in truth["planned_identifiers"]}
    labels = {str(x["alert_id"]): tuple(x["identifier"]) for x in truth["occurrences"]}
    actual = {
        str(row[0]): tuple(map(str, row[1:]))
        for row in raw[["Alert", *identifiers]].itertuples(index=False, name=None)
    }
    if (
        len(actual) != len(raw)
        or len(labels) != len(truth["occurrences"])
        or actual != labels
    ):
        raise ValueError("Ground truth occurrence IDs or identifiers do not match CSV")
    if len(planned) != len(truth["planned_identifiers"]) or any(
        x["group"] != planned.get(tuple(x["identifier"])) for x in truth["occurrences"]
    ):
        raise ValueError("Inconsistent planted labels")
    return planned, set(actual.values()), truth["scenario"]


def environment():
    return {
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
                "threadpoolctl",
                "PyYAML",
                "tqdm",
            )
        },
    }


def _write_json(path, value):
    path.write_text(
        json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def graph_svg(path, graph, reverse, clusters):
    """Draw actual weighted graph using deterministic layout and a node key."""
    nodes = sorted(graph, key=lambda node: reverse[node])
    canonical = nx.Graph()
    canonical.add_nodes_from(nodes)
    for a, b, attrs in sorted(graph.edges(data=True), key=lambda e: sorted(e[:2])):
        canonical.add_edge(a, b, **attrs)
    positions = nx.spring_layout(canonical, seed=42, weight="weight") if nodes else {}
    numbers = {node: i + 1 for i, node in enumerate(nodes)}
    membership = {node: i for i, group in enumerate(clusters) for node in group}
    w, h = 900, 520 + 23 * len(nodes)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="white"/>',
        '<g font-family="sans-serif" fill="#172033">',
        '<text x="24" y="32" font-size="21" font-weight="bold">Temporal association graph</text>',
        '<text x="24" y="55" font-size="13">Edge width: accumulated temporal weight. Node color: final discovered group.</text>',
    ]
    coords = {
        node: (450 + 365 * float(pos[0]), 270 + 185 * float(pos[1]))
        for node, pos in positions.items()
    }
    maximum = max((d["weight"] for _, _, d in canonical.edges(data=True)), default=1)
    for a, b, attrs in canonical.edges(data=True):
        x, y = coords[a]
        u, v = coords[b]
        weight = float(attrs["weight"])
        width = 0.6 + 4.4 * weight / maximum
        parts.append(
            f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{u:.2f}" y2="{v:.2f}" stroke="#94a3b8" stroke-opacity="0.65" stroke-width="{width:.2f}"><title>Weight {weight:.6g}</title></line>'
        )
    for node in nodes:
        x, y = coords[node]
        group = membership.get(node)
        color = COLORS[group % len(COLORS)] if group is not None else "#9ca3af"
        label = escape(" / ".join(reverse[node]))
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="15" fill="{color}"><title>{label}</title></circle>'
        )
        parts.append(
            f'<text x="{x:.2f}" y="{y + 4:.2f}" text-anchor="middle" fill="white" font-size="11">{numbers[node]}</text>'
        )
        index = numbers[node]
        group_text = f"group {group + 1}" if group is not None else "unassigned"
        parts.append(
            f'<text x="24" y="{500 + index * 23}" font-size="12" fill="{color}">{index}. {label} — {group_text}</text>'
        )
    if not nodes:
        parts.append(
            '<text x="450" y="270" text-anchor="middle">No positive graph edges</text>'
        )
    parts.append("</g></svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def run_pipeline(data_path, config_path, report_dir, diagnostics=True):
    from corr_discovery.config import load_config
    from corr_discovery.data import apply_filters, load_alarm_data
    from corr_discovery.graph import build_intervals
    from corr_discovery.pipeline import discover_correlations
    from corr_discovery.preprocessing import prepare_alarm_data
    from corr_discovery.reporting import save_reports

    started = time.perf_counter()
    config = load_config(config_path)
    raw = load_alarm_data(data_path)
    filtered = apply_filters(raw, config.get("filters"))
    data, encoder = prepare_alarm_data(
        filtered, config["identifiers"], config.get("preprocessing")
    )
    prepared = time.perf_counter()
    clusters, graph = discover_correlations(data, config, show_progress=False)
    discovered = time.perf_counter()
    paths = save_reports(data, clusters, config, report_dir)
    finished = time.perf_counter()
    reverse = {int(code): tuple(map(str, key)) for key, code in encoder.items()}
    assigned = set().union(*clusters) if clusters else set()
    canonical_clusters = sorted([sorted(reverse[int(n)] for n in c) for c in clusters])
    stats = {
        "raw_rows": len(raw),
        "filtered_rows": len(filtered),
        "prepared_rows": len(data),
        "unique_identifiers": len(encoder),
        "graph_nodes": graph.number_of_nodes(),
        "graph_edges": graph.number_of_edges(),
        "connected_components": nx.number_connected_components(graph),
        "discovered_groups": len(clusters),
        "group_sizes": sorted(map(len, clusters)),
        "assigned_identifiers": len(assigned),
        "unassigned_identifiers": len(encoder) - len(assigned),
        "report_count": len(paths),
        "graph_density": nx.density(graph),
        "observation_span_seconds": float(
            (data["Clear Time"].max() - data["Created"].min()).total_seconds()
        ),
        "runtime_seconds": {
            "prepare": prepared - started,
            "discover": discovered - prepared,
            "reports": finished - discovered,
            "total": finished - started,
        },
    }
    if diagnostics:
        intervals, _ = build_intervals(
            data, config["interval_frequency"], config["minimum_support"]
        )
        stats["interval_count"] = len(intervals)
        stats["empty_interval_count"] = sum(not x for x in intervals["sequences"])
    return stats, raw, config, graph, reverse, clusters, canonical_clusters


def evaluate(args):
    args.output.mkdir(parents=True, exist_ok=False)
    stats, raw, config, graph, reverse, clusters, canonical = run_pipeline(
        args.data, args.config, args.output / "reports"
    )
    stats["groups"] = canonical
    stats["unassigned_members"] = sorted(
        set(reverse.values()) - {x for c in canonical for x in c}
    )
    stats["edges"] = sorted(
        (
            {
                "endpoints": sorted([reverse[a], reverse[b]]),
                "weight": float(d["weight"]),
            }
            for a, b, d in graph.edges(data=True)
        ),
        key=lambda edge: edge["endpoints"],
    )
    stats["input_sha256"] = _hash(args.data)
    stats["config_sha256"] = _hash(args.config)
    if args.truth:
        planned, observed, scenario = read_truth(args.truth, raw, config["identifiers"])
        stats["scenario"] = scenario
        stats["truth_sha256"] = _hash(args.truth)
        stats["quality"] = score_memberships(planned, observed, canonical)
    else:
        stats["quality"] = None
    graph_svg(args.output / "graph.svg", graph, reverse, clusters)
    _write_json(args.output / "evaluation.json", stats)
    _write_json(args.output / "environment.json", environment())
    print(
        json.dumps(
            {k: v for k, v in stats.items() if k not in {"edges", "groups"}}, indent=2
        )
    )


def benchmark(args):
    from corr_discovery.synthetic import Scenario, write_scenario

    args.output.mkdir(parents=True, exist_ok=False)
    rows = []
    for incidents in [16, 166, 1666] if args.large else [16, 166]:
        scenario = Scenario(seed=42, incidents=incidents, spacing_seconds=180)
        path, _ = write_scenario(scenario, args.output / f"input_{incidents}")
        durations = []
        for repeat in range(args.repeats):
            with tempfile.TemporaryDirectory() as temporary:
                stats, *_ = run_pipeline(
                    path, args.config, Path(temporary), diagnostics=(repeat == 0)
                )
            if repeat == 0:
                first = stats
            durations.append(stats["runtime_seconds"])
            print(
                f"{stats['raw_rows']} rows repeat {repeat + 1}: {durations[-1]['total']:.3f}s",
                flush=True,
            )
        row = {k: v for k, v in first.items() if k != "runtime_seconds"}
        row.update(
            {
                "input_sha256": _hash(path),
                "repeats": args.repeats,
                "runs_seconds": durations,
                "median_total_seconds": statistics.median(
                    x["total"] for x in durations
                ),
                "median_discovery_seconds": statistics.median(
                    x["discover"] for x in durations
                ),
            }
        )
        rows.append(row)
        _write_json(
            args.output / "benchmark.json",
            {
                "config_sha256": _hash(args.config),
                "scenario_base": {"seed": 42, "spacing_seconds": 180},
                "workloads": rows,
            },
        )
    _write_json(args.output / "environment.json", environment())
    with (args.output / "benchmark.csv").open(
        "w", encoding="utf-8", newline=""
    ) as file:
        fields = [
            "raw_rows",
            "prepared_rows",
            "interval_count",
            "graph_nodes",
            "graph_edges",
            "repeats",
            "median_total_seconds",
            "median_discovery_seconds",
        ]
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    benchmark_svg(args.output / "runtime.svg", rows)


def benchmark_svg(path, rows):
    maximum = max((r["median_total_seconds"] for r in rows), default=1) or 1
    h = 100 + 72 * len(rows)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}">',
        f'<rect width="760" height="{h}" fill="white"/>',
        '<g font-family="sans-serif" fill="#172033"><text x="20" y="30" font-size="20" font-weight="bold">Median pipeline runtime</text>',
        '<text x="20" y="53" font-size="12">Synthetic workloads; record and interval counts increase together.</text>',
    ]
    for i, row in enumerate(rows):
        y = 72 + 72 * i
        seconds = row["median_total_seconds"]
        width = 490 * seconds / maximum
        parts.append(
            f'<text x="20" y="{y + 13}" font-size="13">{row["raw_rows"]:,} records / {row["interval_count"]:,} intervals</text>'
        )
        parts.append(
            f'<rect x="20" y="{y + 22}" width="{width:.2f}" height="22" rx="3" fill="#2563eb"/>'
        )
        parts.append(
            f'<text x="{30 + width:.2f}" y="{y + 38}" font-size="13">{seconds:.3f} s</text>'
        )
    parts.append("</g></svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    ev = sub.add_parser("evaluate")
    ev.add_argument("--data", type=Path, required=True)
    ev.add_argument("--truth", type=Path)
    bench = sub.add_parser("benchmark")
    bench.add_argument(
        "--large", action="store_true", help="Include approximately 10,000 rows"
    )
    bench.add_argument("--repeats", type=int, default=3)
    for item in (ev, bench):
        item.add_argument("--config", type=Path, default=Path("configs/example.yml"))
        item.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "benchmark" and args.repeats < 1:
        parser.error("--repeats must be positive")
    if args.command == "evaluate":
        evaluate(args)
    else:
        benchmark(args)


if __name__ == "__main__":
    main()

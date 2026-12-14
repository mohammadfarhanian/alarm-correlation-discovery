import json
from xml.etree import ElementTree

import networkx as nx
import pandas as pd
import pytest

from corr_discovery.evaluation import (
    IDENTIFIERS,
    graph_svg,
    read_truth,
    run_pipeline,
    score_memberships,
)
from corr_discovery.synthetic import Scenario, write_scenario


def ident(name):
    return (name, "Cell", "SYN-CELL-001")


def test_perfect_memberships():
    a, b, c, d, noise = map(ident, "abcdn")
    result = score_memberships(
        {a: "G1", b: "G1", c: "G2", d: "G2"},
        {a, b, c, d, noise},
        [{a, b}, {c, d}],
    )
    assert result["adjusted_rand_index"] == 1
    assert result["pairwise_f1"] == 1
    assert result["planted_assignment_coverage"] == 1
    assert result["observed_assignment_coverage"] == 0.8
    assert result["assigned_noise_identifiers"] == 0


def test_missing_and_noise_penalized():
    a, b, c, noise = map(ident, "abcn")
    result = score_memberships(
        {a: "G1", b: "G1", c: "G1"}, {a, b, noise}, [{a, b, noise}]
    )
    assert result["planned_not_observed"] == 1
    assert result["true_positive_pairs"] == 1
    assert result["false_positive_pairs"] == 2
    assert result["false_negative_pairs"] == 2
    assert result["pairwise_precision"] == pytest.approx(1 / 3)
    assert result["pairwise_recall"] == pytest.approx(1 / 3)
    assert result["planted_assignment_coverage"] == pytest.approx(2 / 3)
    assert result["assigned_noise_identifiers"] == 1
    assert result["adjusted_rand_index"] < 1


def test_all_unassigned_not_dropped():
    a, b = map(ident, "ab")
    result = score_memberships({a: "G1", b: "G1"}, {a, b}, [])
    assert result["universe_identifiers"] == 2
    assert result["pairwise_precision"] is None
    assert result["pairwise_recall"] == 0
    assert result["pairwise_f1"] == 0
    assert result["observed_assignment_coverage"] == 0


def test_undefined_metrics():
    result = score_memberships({}, set(), [])
    assert result["adjusted_rand_index"] is None
    assert result["pairwise_f1"] is None
    assert result["observed_assignment_coverage"] is None


@pytest.mark.parametrize("unknown", [True, False])
def test_invalid_partition(unknown):
    a, b = map(ident, "ab")
    clusters = [{a, b}] if unknown else [{a}, {a}]
    with pytest.raises(ValueError, match="partition"):
        score_memberships({a: "G1"}, {a}, clusters)


def test_truth_matches_generated_csv(tmp_path):
    path, truth_path = write_scenario(Scenario(), tmp_path / "scenario")
    raw = pd.read_csv(path)
    planned, observed, scenario = read_truth(truth_path, raw, IDENTIFIERS)
    assert len(planned) == len(observed) == 6
    assert scenario["seed"] == 42
    raw.loc[0, "Alert Name"] = "WRONG"
    with pytest.raises(ValueError, match="do not match"):
        read_truth(truth_path, raw, IDENTIFIERS)


def test_svg_represents_graph_and_escapes_text(tmp_path):
    graph = nx.Graph()
    graph.add_edge(0, 1, weight=3.5)
    path = tmp_path / "graph.svg"
    graph_svg(path, graph, {0: ident("A&<B"), 1: ident("B")}, [{0, 1}])
    root = ElementTree.parse(path).getroot()
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert len(root.findall(".//s:line", ns)) == 1
    assert len(root.findall(".//s:circle", ns)) == 2
    assert "Weight 3.5" in path.read_text()
    assert "A&amp;&lt;B" in path.read_text()


def test_clean_pipeline_evaluation(root, tmp_path):
    path, truth_path = write_scenario(Scenario(), tmp_path / "scenario")
    stats, raw, config, _, _, _, groups = run_pipeline(
        path, root / "configs/example.yml", tmp_path / "reports"
    )
    planned, observed, _ = read_truth(truth_path, raw, config["identifiers"])
    result = score_memberships(planned, observed, groups)
    assert stats["raw_rows"] == 72
    assert stats["graph_nodes"] == 6
    assert stats["discovered_groups"] == 2
    assert stats["report_count"] == 2
    assert stats["interval_count"] > 0
    assert result["pairwise_f1"] == 1
    assert json.dumps(result, allow_nan=False)

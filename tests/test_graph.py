import networkx as nx
import pytest

from corr_discovery.graph import (
    _temporal_edge_increment,
    build_correlation_graph,
    build_intervals,
    connected_partitions,
    positive_components,
)


@pytest.mark.parametrize(
    ("seconds", "weight"),
    [(0, 2), (29, 2), (30, 2), (31, 29 / 15), (45, 1), (59, 1 / 15), (60, 0), (61, 0)],
)
def test_temporal_weight_thresholds(seconds, weight):
    assert _temporal_edge_increment(seconds / 60) == pytest.approx(weight)


def test_legacy_duration_accumulates_weight_per_interval(alarm_rows):
    data = alarm_rows([(0, 0, 90), (1, 0, 90), (0, 0, 60)])
    intervals, support = build_intervals(data, "30s", 0)
    assert intervals.sequences.tolist() == [{0, 1}] * 3
    assert support == {0: 1.0, 1: 1.0}
    graph = build_correlation_graph(intervals, data, support, False)
    assert graph[0][1]["weight"] == 6


def test_legacy_boundary_latest_occurrence_mismatch(alarm_rows):
    # In the third interval, code 0 is active via its old occurrence.
    # Its new occurrence begins exactly at the right boundary. Graph weighting
    # nevertheless uses that new timestamp, making the gap to code 1 zero-weight.
    data = alarm_rows([(0, 0, 90), (1, 0, 90), (0, 90, 120)])
    intervals, support = build_intervals(data, "30s", 0)
    assert intervals.sequences.tolist() == [{0, 1}, {0, 1}, {0, 1}, {0}]
    graph = build_correlation_graph(intervals, data, support, False)
    assert graph[0][1]["weight"] == 4


def test_support_includes_empty_intervals_and_filters(alarm_rows):
    data = alarm_rows([(0, 0, 30), (1, 90, 120)])
    intervals, support = build_intervals(data, "30s", 0.3)
    assert intervals.sequences.tolist() == [{0}, set(), set(), {1}]
    assert support == {0: 0.25, 1: 0.25}
    assert intervals.filtered_sequences.tolist() == [set()] * 4
    assert (
        build_correlation_graph(intervals, data, support, False).number_of_nodes() == 0
    )


def test_unassigned_and_positive_components():
    graph = nx.Graph()
    graph.add_weighted_edges_from([(0, 1, 2), (2, 3, 0), (4, 5, -1)])
    graph.add_node(6)
    components, isolated, positive = positive_components(graph)
    assert [set(part) for part in components] == [{0, 1}]
    assert set(isolated) == {2, 3, 4, 5, 6}
    assert set(positive) == {0, 1}
    assert connected_partitions(graph, {0, 1, 6}) == [{0, 1}]


def test_pipeline_does_not_force_unrelated_identifiers_into_groups(alarm_rows):
    from corr_discovery.pipeline import discover_correlations

    data = alarm_rows([(0, 0, 30), (1, 90, 120)])
    groups, graph = discover_correlations(
        data, {"interval_frequency": "30s", "minimum_support": 0}, False
    )
    assert groups == []
    assert graph.number_of_nodes() == 0

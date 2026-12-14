import networkx as nx

from corr_discovery.clustering import split_community
from corr_discovery.community import detect_communities


def canonical(groups):
    return {frozenset(group) for group in groups}


def test_small_communities():
    for size in (1, 2):
        graph = nx.complete_graph(size)
        assert detect_communities(graph) == [set(graph)]
    assert split_community(nx.complete_graph(3)) == [{0, 1, 2}]


def test_louvain_threshold_fallback():
    graph = nx.complete_graph(3)
    assert detect_communities(graph, {"modularity_threshold": 1}) == [set(graph)]


def test_spectral_search_partition_and_seed():
    graph = nx.Graph()
    graph.add_weighted_edges_from(
        [(a, b, 10) for a, b in nx.complete_graph(4).edges()]
        + [(a + 4, b + 4, 10) for a, b in nx.complete_graph(4).edges()]
        + [(3, 4, 0.1)]
    )
    settings = {"maximum_components": 2, "maximum_clusters": 2, "random_seed": 42}
    first = split_community(graph, settings)
    second = split_community(graph, settings)
    assert canonical(first) == canonical(second)
    assert len(first) == 2
    assert set().union(*first) == set(graph)
    assert sum(map(len, first)) == len(graph)


def test_spectral_fallback_when_no_candidates():
    graph = nx.complete_graph(4)
    assert split_community(graph, {"maximum_components": 1}) == [set(graph)]


def test_louvain_seeded_partition_on_connected_graph():
    graph = nx.Graph()
    graph.add_weighted_edges_from(
        [(a, b, 10) for a, b in nx.complete_graph(4).edges()]
        + [(a + 4, b + 4, 10) for a, b in nx.complete_graph(4).edges()]
        + [(3, 4, 0.1)]
    )
    first = detect_communities(graph, {"random_seed": 42})
    second = detect_communities(graph, {"random_seed": 42})
    assert canonical(first) == canonical(second)
    assert canonical(first) == {frozenset(range(4)), frozenset(range(4, 8))}

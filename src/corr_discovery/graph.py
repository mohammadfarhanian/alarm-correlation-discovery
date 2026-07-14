import logging
from collections import defaultdict
from itertools import combinations

import networkx as nx
import pandas as pd
from tqdm import tqdm

from corr_discovery.schema import CLEARED_AT, CREATED_AT, ENCODED_ID

logger = logging.getLogger(__name__)


def build_intervals(
    data: pd.DataFrame,
    frequency: str,
    minimum_support: float,
) -> tuple[pd.DataFrame, dict[int, float]]:
    start = data[CREATED_AT].min().floor(frequency)
    end = max(data[CREATED_AT].max(), data[CLEARED_AT].max()).ceil(frequency)
    boundaries = pd.date_range(start=start, end=end, freq=frequency)
    if len(boundaries) < 2:
        boundaries = pd.DatetimeIndex([start, start + pd.Timedelta(frequency)])

    rows = []
    for interval_start, interval_end in zip(
        boundaries[:-1], boundaries[1:], strict=True
    ):
        active = data.loc[
            (data[CREATED_AT] < interval_end) & (data[CLEARED_AT] > interval_start),
            ENCODED_ID,
        ]
        rows.append((interval_start, interval_end, set(active.tolist())))

    intervals = pd.DataFrame(rows, columns=["start", "end", "sequences"])
    exploded = intervals["sequences"].explode().dropna()
    support = (exploded.value_counts() / len(intervals)).to_dict()
    intervals["filtered_sequences"] = intervals["sequences"].map(
        lambda sequence: {
            item for item in sequence if support.get(item, 0) >= minimum_support
        }
    )
    return intervals, support


def build_correlation_graph(
    intervals: pd.DataFrame,
    data: pd.DataFrame,
    support: dict[int, float],
    show_progress: bool = True,
) -> nx.Graph:
    edge_weights: dict[tuple[int, int], float] = defaultdict(float)
    nodes = set()

    iterator = intervals.itertuples(index=False)
    if show_progress:
        iterator = tqdm(iterator, total=len(intervals), desc="Building graph")

    for row in iterator:
        sequence = row.filtered_sequences
        if len(sequence) < 2:
            continue

        active = data.loc[
            (data[CLEARED_AT] > row.start) & (data[CREATED_AT] <= row.end),
            [ENCODED_ID, CREATED_AT],
        ]
        latest_created = active.groupby(ENCODED_ID)[CREATED_AT].max().to_dict()

        for first, second in combinations(sorted(sequence), 2):
            first_created = latest_created.get(first)
            second_created = latest_created.get(second)
            if first_created is None or second_created is None:
                continue

            gap_minutes = abs(first_created - second_created).total_seconds() / 60
            increment = _temporal_edge_increment(gap_minutes)
            if increment <= 0:
                continue

            nodes.update((first, second))
            edge_weights[(first, second)] += increment

    graph = nx.Graph()
    graph.add_nodes_from((node, {"support": support.get(node, 0.0)}) for node in nodes)
    graph.add_edges_from(
        (first, second, {"weight": weight})
        for (first, second), weight in edge_weights.items()
        if weight > 0
    )

    logger.info(
        "Built graph with %d nodes and %d edges",
        graph.number_of_nodes(),
        graph.number_of_edges(),
    )
    return graph


def positive_components(graph: nx.Graph) -> tuple[list[nx.Graph], list[int], nx.Graph]:
    positive_graph = graph.copy()
    non_positive = [
        (first, second)
        for first, second, attributes in positive_graph.edges(data=True)
        if attributes.get("weight", 0) <= 0
    ]
    positive_graph.remove_edges_from(non_positive)

    isolated = list(nx.isolates(positive_graph))
    positive_graph.remove_nodes_from(isolated)
    components = [
        positive_graph.subgraph(nodes).copy()
        for nodes in nx.connected_components(positive_graph)
    ]
    return components, isolated, positive_graph


def connected_partitions(graph: nx.Graph, nodes: set[int]) -> list[set[int]]:
    subgraph = graph.subgraph(nodes).copy()
    subgraph.remove_nodes_from(list(nx.isolates(subgraph)))
    return list(nx.connected_components(subgraph))


def _temporal_edge_increment(gap_minutes: float) -> float:
    if gap_minutes <= 0.5:
        return 2.0
    if gap_minutes <= 1.0:
        return 4.0 * (1.0 - gap_minutes)
    return 0.0

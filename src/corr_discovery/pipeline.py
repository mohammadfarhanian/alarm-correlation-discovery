import logging
import time
from itertools import chain

import networkx as nx
import pandas as pd

from corr_discovery.clustering import split_community
from corr_discovery.community import detect_communities
from corr_discovery.graph import (
    build_correlation_graph,
    build_intervals,
    connected_partitions,
    positive_components,
)

logger = logging.getLogger(__name__)


def discover_correlations(
    data: pd.DataFrame,
    config: dict,
    show_progress: bool = True,
) -> tuple[list[set[int]], nx.Graph]:
    started = time.perf_counter()

    intervals, support = build_intervals(
        data,
        frequency=config["interval_frequency"],
        minimum_support=config["minimum_support"],
    )
    logger.info("Created %d time intervals", len(intervals))

    graph = build_correlation_graph(intervals, data, support, show_progress)
    components, isolated, positive_graph = positive_components(graph)
    logger.info(
        "Found %d connected components and %d isolated nodes",
        len(components),
        len(isolated),
    )

    communities = list(
        chain.from_iterable(
            detect_communities(component, config.get("community_detection"))
            for component in components
        )
    )
    communities = list(
        chain.from_iterable(
            connected_partitions(positive_graph, community) for community in communities
        )
    )

    clusters = list(
        chain.from_iterable(
            split_community(
                positive_graph.subgraph(community),
                config.get("spectral_clustering"),
            )
            for community in communities
        )
    )
    clusters = list(
        chain.from_iterable(
            connected_partitions(positive_graph, cluster) for cluster in clusters
        )
    )

    logger.info(
        "Discovered %d alarm groups in %.2f seconds",
        len(clusters),
        time.perf_counter() - started,
    )
    return clusters, positive_graph

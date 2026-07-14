import logging

import networkx as nx
import numpy as np
from networkx.algorithms.community import louvain_communities
from networkx.algorithms.community.quality import modularity

logger = logging.getLogger(__name__)


def detect_communities(graph: nx.Graph, settings: dict | None = None) -> list[set[int]]:
    settings = settings or {}
    if graph.number_of_nodes() < 3:
        return [set(graph.nodes())]

    resolution_min = settings.get("resolution_min", 0.1)
    resolution_max = settings.get("resolution_max", 2.0)
    resolution_step = settings.get("resolution_step", 0.1)
    threshold = settings.get("modularity_threshold", 0.3)
    seed = settings.get("random_seed", 42)

    best_communities = [set(graph.nodes())]
    best_modularity = float("-inf")
    best_resolution = resolution_min

    resolutions = np.arange(
        resolution_min,
        resolution_max + resolution_step / 2,
        resolution_step,
    )
    for resolution in resolutions:
        communities = louvain_communities(
            graph,
            weight="weight",
            resolution=float(resolution),
            seed=seed,
        )
        score = modularity(graph, communities, weight="weight")
        if score > best_modularity:
            best_modularity = score
            best_resolution = float(resolution)
            best_communities = [set(community) for community in communities]

    logger.info(
        "Louvain resolution %.2f produced modularity %.3f",
        best_resolution,
        best_modularity,
    )
    if best_modularity < threshold:
        return [set(graph.nodes())]
    return best_communities

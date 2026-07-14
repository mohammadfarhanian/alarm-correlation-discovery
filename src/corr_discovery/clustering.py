import logging

import networkx as nx
import numpy as np
from sklearn.cluster import SpectralClustering
from sklearn.manifold import SpectralEmbedding
from sklearn.metrics import silhouette_score

logger = logging.getLogger(__name__)


def split_community(graph: nx.Graph, settings: dict | None = None) -> list[set[int]]:
    settings = settings or {}
    node_count = graph.number_of_nodes()
    if node_count < 4:
        return [set(graph.nodes())]

    max_components = min(settings.get("maximum_components", 8), node_count - 1)
    max_clusters = min(settings.get("maximum_clusters", 15), node_count - 1)
    seed = settings.get("random_seed", 42)
    n_neighbors = min(10, node_count - 1)

    adjacency = nx.to_numpy_array(graph, weight="weight")
    nodes = np.asarray(list(graph.nodes()))

    best_score = float("-inf")
    best_labels = None

    for component_count in range(2, max_components + 1):
        try:
            embedding = SpectralEmbedding(
                n_components=component_count,
                affinity="nearest_neighbors",
                n_neighbors=n_neighbors,
                random_state=seed,
            ).fit_transform(adjacency)
        except (ValueError, np.linalg.LinAlgError):
            continue

        for cluster_count in range(2, max_clusters + 1):
            try:
                labels = SpectralClustering(
                    n_clusters=cluster_count,
                    affinity="nearest_neighbors",
                    n_neighbors=n_neighbors,
                    assign_labels="kmeans",
                    random_state=seed,
                ).fit_predict(embedding)
                score = silhouette_score(embedding, labels)
            except (ValueError, np.linalg.LinAlgError):
                continue

            if score > best_score:
                best_score = score
                best_labels = labels

    if best_labels is None:
        return [set(graph.nodes())]

    clusters = [
        set(nodes[best_labels == label].tolist()) for label in np.unique(best_labels)
    ]
    logger.info(
        "Spectral clustering split %d nodes into %d groups (silhouette %.3f)",
        node_count,
        len(clusters),
        best_score,
    )
    return clusters

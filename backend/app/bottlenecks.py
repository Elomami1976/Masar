"""Bottleneck detection module.

Identifies bottleneck segments where congestion is highest and
where upstream queuing propagates (high congestion + high centrality).
"""

import networkx as nx
from typing import Any
from app.models import Bottleneck, CongestionSegment


def detect_bottlenecks(
    congestion_segments: list[CongestionSegment],
    road_network_geojson: dict,
    top_n: int = 10,
) -> list[Bottleneck]:
    """Detect bottleneck locations from congestion data.

    Uses a combination of:
    1. Congestion index (direct measure)
    2. Network centrality (betweenness centrality in the road graph)

    Returns the top N bottlenecks ranked by combined score.
    """
    if not congestion_segments:
        return []

    # Build a simple graph from the road network for centrality
    G = _build_graph(road_network_geojson)

    # Compute betweenness centrality for edges
    betweenness = {}
    if G.number_of_edges() > 0:
        try:
            edge_betweenness = nx.edge_betweenness_centrality(G, weight="length")
            betweenness = {
                (u, v): val for (u, v, k), val in edge_betweenness.items()
            }
        except Exception:
            pass

    bottlenecks = []
    for idx, seg in enumerate(congestion_segments):
        # Get centrality for this segment
        centrality = _get_segment_centrality(seg.geometry, G, betweenness)

        # Combined score: weighted average of congestion and centrality
        congestion_weight = 0.7
        centrality_weight = 0.3
        score = (
            congestion_weight * seg.congestion_index
            + centrality_weight * centrality
        )

        if score > 0:
            bottlenecks.append(
                Bottleneck(
                    geometry=seg.geometry,
                    congestion_index=seg.congestion_index,
                    centrality=round(centrality, 6),
                    score=round(score, 6),
                    road_name=seg.road_name,
                )
            )

    # Sort by score descending and return top N
    bottlenecks.sort(key=lambda b: b.score, reverse=True)
    return bottlenecks[:top_n]


def _build_graph(road_network_geojson: dict) -> nx.MultiDiGraph:
    """Build a NetworkX graph from road network GeoJSON."""
    G = nx.MultiDiGraph()
    features = road_network_geojson.get("features", [])

    for feat in features:
        geom = feat.get("geometry", {})
        props = feat.get("properties", {})
        if geom.get("type") != "LineString":
            continue

        coords = geom.get("coordinates", [])
        if len(coords) < 2:
            continue

        length = props.get("length", 1)
        highway = props.get("highway", "unclassified")

        # Create nodes from each coordinate
        for i in range(len(coords) - 1):
            u = tuple(coords[i])
            v = tuple(coords[i + 1])
            G.add_edge(u, v, length=length, highway=highway)

    return G


def _get_segment_centrality(
    geometry: Any,
    G: nx.MultiDiGraph,
    betweenness: dict,
) -> float:
    """Get the centrality score for a road segment.

    Tries to match the segment's geometry to edges in the graph.
    """
    if not geometry or G.number_of_edges() == 0:
        return 0.0

    coords = geometry.get("coordinates", [])
    if len(coords) < 2:
        return 0.0

    u = tuple(coords[0])
    v = tuple(coords[-1])

    # Try exact match
    if G.has_edge(u, v):
        key = (u, v, 0)
        return betweenness.get(key, 0.0)

    # Try reverse
    if G.has_edge(v, u):
        key = (v, u, 0)
        return betweenness.get(key, 0.0)

    return 0.0
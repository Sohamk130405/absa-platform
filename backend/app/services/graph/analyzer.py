"""
Advanced graph pattern detection using NetworkX.
Detects circular flows, layering, and mule account patterns.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import networkx as nx


@dataclass
class GraphPattern:
    pattern_type: str          # circular | layering | hub | mule
    severity: str              # high | critical
    nodes: list[str]
    description: str
    evidence: dict[str, Any]


def detect_circular_transactions(G: nx.DiGraph) -> list[GraphPattern]:
    """Detect cycles in the transaction graph (circular fund movement)."""
    patterns = []
    try:
        cycles = list(nx.simple_cycles(G))
        for cycle in cycles:
            if len(cycle) < 2:
                continue
            # Compute total amount flowing in the cycle
            total = 0.0
            for i in range(len(cycle)):
                src = cycle[i]
                dst = cycle[(i + 1) % len(cycle)]
                if G.has_edge(src, dst):
                    total += G[src][dst].get("amount", 0)

            patterns.append(GraphPattern(
                pattern_type="circular_transaction",
                severity="critical" if len(cycle) >= 3 else "high",
                nodes=cycle,
                description=(
                    f"Circular fund flow detected through {len(cycle)} accounts "
                    f"totalling ₹{total:,.0f}."
                ),
                evidence={
                    "cycle_length": len(cycle),
                    "total_amount": total,
                    "accounts": cycle,
                },
            ))
    except Exception:
        pass
    return patterns


def detect_hub_accounts(G: nx.DiGraph, top_n: int = 3) -> list[GraphPattern]:
    """Detect hub accounts with unusually high centrality (potential coordinators)."""
    patterns = []
    if G.number_of_nodes() < 3:
        return patterns

    try:
        pagerank = nx.pagerank(G, weight="weight")
        sorted_pr = sorted(pagerank.items(), key=lambda x: x[1], reverse=True)

        for node_id, pr_score in sorted_pr[:top_n]:
            if pr_score < 0.15:  # Only flag meaningful hubs
                continue
            in_deg  = G.in_degree(node_id)
            out_deg = G.out_degree(node_id)
            patterns.append(GraphPattern(
                pattern_type="hub_account",
                severity="high",
                nodes=[node_id],
                description=(
                    f"Account {str(node_id)[:12]}… is a high-centrality hub "
                    f"(PageRank: {pr_score:.3f}) with {in_deg} inbound and "
                    f"{out_deg} outbound connections."
                ),
                evidence={
                    "pagerank": pr_score,
                    "in_degree": in_deg,
                    "out_degree": out_deg,
                },
            ))
    except Exception:
        pass
    return patterns


def detect_layering(G: nx.DiGraph, min_hops: int = 3) -> list[GraphPattern]:
    """
    Detect layering: funds moving through multiple intermediary accounts
    (long paths in the graph).
    """
    patterns = []
    if G.number_of_nodes() < min_hops + 1:
        return patterns

    try:
        # Find all simple paths of length >= min_hops
        nodes = list(G.nodes())
        for src in nodes[:10]:  # limit to avoid O(n!) explosion
            for dst in nodes[:10]:
                if src == dst:
                    continue
                try:
                    paths = list(nx.all_simple_paths(G, src, dst, cutoff=6))
                    long_paths = [p for p in paths if len(p) >= min_hops + 1]
                    if long_paths:
                        longest = max(long_paths, key=len)
                        patterns.append(GraphPattern(
                            pattern_type="layering",
                            severity="high",
                            nodes=longest,
                            description=(
                                f"Potential layering detected: funds flow through "
                                f"{len(longest)} accounts from {str(src)[:8]}… "
                                f"to {str(dst)[:8]}…"
                            ),
                            evidence={
                                "hops": len(longest) - 1,
                                "path": [str(n)[:12] for n in longest],
                            },
                        ))
                except nx.NetworkXNoPath:
                    continue
    except Exception:
        pass

    return patterns


def run_all_pattern_detection(G: nx.DiGraph) -> list[GraphPattern]:
    """Run all graph pattern detectors."""
    patterns: list[GraphPattern] = []
    patterns.extend(detect_circular_transactions(G))
    patterns.extend(detect_hub_accounts(G))
    patterns.extend(detect_layering(G))
    # Deduplicate by nodes signature
    seen: set[str] = set()
    unique: list[GraphPattern] = []
    for p in patterns:
        key = f"{p.pattern_type}:{sorted(p.nodes)}"
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique

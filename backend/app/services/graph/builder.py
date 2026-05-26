"""
Build a directed transaction graph using NetworkX and export to Cytoscape.js JSON.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

import networkx as nx

from app.services.fraud_detection.risk_scorer import score_to_level


def build_graph(accounts: list[dict], transactions: list[dict]) -> nx.DiGraph:
    """
    Build a directed graph from account and transaction data.

    Args:
        accounts: List of account dicts with keys: id, account_holder, bank_name, risk_score
        transactions: List of transaction dicts with keys: account_id, counterparty_account,
                      debit, credit, channel, txn_date
    """
    G = nx.DiGraph()

    # Add account nodes
    for acc in accounts:
        G.add_node(
            acc["id"],
            label=acc.get("account_holder") or acc.get("account_number") or acc["id"][:8],
            bank_name=acc.get("bank_name", ""),
            account_holder=acc.get("account_holder", ""),
            risk_score=acc.get("risk_score", 0),
            total_credit=acc.get("total_credit", 0),
            total_debit=acc.get("total_debit", 0),
            transaction_count=0,
        )

    # Aggregate edges from transactions
    edge_data: dict[tuple, dict] = defaultdict(lambda: {
        "amount": 0.0, "count": 0, "channels": set(),
        "first_seen": None, "last_seen": None,
    })

    for txn in transactions:
        src = txn.get("account_id")
        dst = txn.get("counterparty_account")
        if not src or not dst or src == dst:
            continue
        if dst not in G:
            G.add_node(dst, label=dst[:12], risk_score=0, bank_name="",
                       account_holder="", total_credit=0, total_debit=0, transaction_count=0)

        key = (src, dst)
        amount = txn.get("debit") or txn.get("credit") or 0
        edge_data[key]["amount"] += amount
        edge_data[key]["count"] += 1
        edge_data[key]["channels"].add(txn.get("channel", "OTHER"))

        txn_date = txn.get("txn_date")
        if txn_date:
            if edge_data[key]["first_seen"] is None or txn_date < edge_data[key]["first_seen"]:
                edge_data[key]["first_seen"] = txn_date
            if edge_data[key]["last_seen"] is None or txn_date > edge_data[key]["last_seen"]:
                edge_data[key]["last_seen"] = txn_date

        if src in G.nodes:
            G.nodes[src]["transaction_count"] += 1

    # Add edges
    for (src, dst), data in edge_data.items():
        G.add_edge(
            src, dst,
            amount=data["amount"],
            transaction_count=data["count"],
            channels=list(data["channels"]),
            first_seen=str(data["first_seen"]) if data["first_seen"] else None,
            last_seen=str(data["last_seen"]) if data["last_seen"] else None,
            weight=data["amount"],
        )

    return G


def analyze_graph(G: nx.DiGraph) -> dict[str, Any]:
    """Run centrality and community analysis."""
    if G.number_of_nodes() == 0:
        return {}

    results: dict[str, Any] = {}

    # Centrality measures
    try:
        results["pagerank"] = nx.pagerank(G, weight="weight")
    except Exception:
        results["pagerank"] = {}

    try:
        results["betweenness"] = nx.betweenness_centrality(G, weight="weight")
    except Exception:
        results["betweenness"] = {}

    # Strongly connected components (circular flows)
    sccs = list(nx.strongly_connected_components(G))
    results["circular_groups"] = [list(s) for s in sccs if len(s) > 1]

    return results


def to_cytoscape(G: nx.DiGraph, analysis: dict[str, Any] | None = None) -> dict[str, Any]:
    """Export graph to Cytoscape.js elements format."""
    analysis = analysis or {}
    pagerank = analysis.get("pagerank", {})
    betweenness = analysis.get("betweenness", {})

    nodes = []
    for node_id, data in G.nodes(data=True):
        risk_score = data.get("risk_score", 0)
        pr = pagerank.get(node_id, 0)
        bc = betweenness.get(node_id, 0)
        level = score_to_level(risk_score)

        nodes.append({
            "data": {
                "id": str(node_id),
                "label": data.get("label", str(node_id)[:12]),
                "bank_name": data.get("bank_name", ""),
                "account_holder": data.get("account_holder", ""),
                "risk_score": risk_score,
                "risk_level": level,
                "total_credit": data.get("total_credit", 0),
                "total_debit": data.get("total_debit", 0),
                "transaction_count": data.get("transaction_count", 0),
                "pagerank": round(pr, 4),
                "betweenness": round(bc, 4),
                # Visual properties
                "size": max(20, min(80, 20 + pr * 1000)),
            }
        })

    edges = []
    for i, (src, dst, data) in enumerate(G.edges(data=True)):
        amount = data.get("amount", 0)
        edges.append({
            "data": {
                "id": f"e{i}",
                "source": str(src),
                "target": str(dst),
                "amount": amount,
                "transaction_count": data.get("transaction_count", 1),
                "channels": data.get("channels", []),
                "first_seen": data.get("first_seen"),
                "last_seen": data.get("last_seen"),
                # Visual: edge width proportional to log(amount)
                "width": max(1, min(12, 1 + (amount / 100_000))),
            }
        })

    return {"nodes": nodes, "edges": edges}

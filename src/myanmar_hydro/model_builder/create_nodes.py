""" """
from typing import List, Dict, Optional


def create_agg_node(
        node_name: str, nodes: List[str], factors: List[str]) -> Dict:
    """ Creates an `AggregatedNode` node"""
    node_entry = {
        "name": node_name,
        "type": "aggregatednode",
        "nodes": nodes,
        "factors": factors
    }
    return node_entry


def create_res_node(
        node_name: str, max_vol: float, position: Dict, 
        init_vol: Optional[float] = None, min_vol: Optional[float] = None,
        cost: Optional[float] = None) -> Dict:
    """Create a reservoir node"""
    if init_vol is None:
        init_vol = max_vol
    if min_vol is None:
        min_vol = 0.0
    node_entry = {
        "name": node_name,
        "type": "storage",
        "initial_volume": init_vol,
        "min_volume": min_vol,
        "max_volume": max_vol,
        "position": position
    }
    if cost is not None:
        node_entry["cost"] = cost
    return node_entry


def create_link_node(
        node_name: str, position: Dict, cost: Optional[float]) -> Dict:
    """ """
    node_entry = {
        "name": node_name,
        "type": "link",
        "position": position
    }
    if cost is not None:
        node_entry["cost"] = cost
    return node_entry
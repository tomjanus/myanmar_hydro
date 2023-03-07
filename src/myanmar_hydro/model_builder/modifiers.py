""" Unit functions for modifying nodes, parameters and recorders """
from typing import Dict, Protocol, Union
import copy


class DictModifier(Protocol):
    """ """
    def __call__(self, input_data: Dict, inplace: bool = False) -> Dict:
        ...


def modify_return_node_data(node: Dict, inplace: bool = False) -> Dict:
    """ """
    if not inplace:
        node = copy.deepcopy(node)
    node["type"] = "input"
    node.pop("flow", None)
    return node


def add_cost(node: Dict, cost_value: float, inplace: bool = False) -> Dict:
    """Adds cost value to a node. Useful for changing cost allocations on a
    group of nodes in order to drive/enforce water allocation priorities to
    certain nodes, e.g. make sure that irrigation demands always have high
    priority and the water allocation model always tries to allocate the maximum
    required amount of water to those nodes at each time step."""
    if not inplace:
        node = copy.deepcopy(node)
    node["cost"] = cost_value
    return node


def add_max_flow(node: Dict, max_flow: Union[float, str],
                 inplace: bool = False) -> Dict:
    """ """
    if not inplace:
        node = copy.deepcopy(node)
    node['max_flow'] = max_flow
    return node
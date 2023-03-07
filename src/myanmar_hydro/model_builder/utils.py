""" """
from typing import Dict, Optional
from .coordinates import Coordinate


def get_coordinate_from_node(node: Dict) -> Optional[Coordinate]:
    """ """
    try:
        position: Dict = node['position']
    except KeyError:
        return None
    return Coordinate(
        longitude=position['geographic'][0],
        latitude=position['geographic'][1])


def evap_par_from_node(node_name: str) -> str:
    """ Lexically construct evaporation parameter name from node name, following
    local modelling convention."""
    return "__" + node_name + "__:evaporation"


def rain_par_from_node(node_name: str) -> str:
    """ Lexically construct rain parameter name from node name, following
    local modelling convention."""
    return "__" + node_name + "__:rain"


def create_position_entry(coord: Coordinate) -> Dict:
    """ """
    return {"geographic": [coord.longitude, coord.latitude]}
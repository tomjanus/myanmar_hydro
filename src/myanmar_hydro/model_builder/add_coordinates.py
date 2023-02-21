""" Code for adding coordinates to nodes that do not have coordinates """
from __future__ import annotations
from typing import List, Optional, Dict
import pathlib
from dataclasses import dataclass
import copy
import math
import random
from myanmar_hydro.utils import get_package_file, load_json
from myanmar_hydro.model_builder.network_transformations import (
    model_files_per_basin, Transformation)


EARTH_RADIUS = 6_378_137  # METRES


def random_degree() -> float:
    """Get a random angle in degrees"""
    return float(random.randint(0, 360))


@dataclass
class Coordinate:
    """ """
    longitude: float
    latitude: float
    
    def __add__(self, coord_two: Coordinate) -> Coordinate:
        longitude = self.longitude + coord_two.longitude
        latitude = self.latitude + coord_two.latitude
        return Coordinate(longitude, latitude)
    
    @classmethod
    def from_list(cls, coord_list: List[float, float]) -> Coordinate:
        return cls(coord_list[0], coord_list[1])
    
    def to_list(self) -> List[float, float]:
        return [self.longitude, self.latitude]

    def offset_polar(
            self, radius_m: float, theta_deg: float, 
            inplace: bool = False) -> Coordinate:
        """A simplified method only for visualisation purposes. In order to
        derive correct offsets and coordinates, please refer to 
        https://pypi.org/project/haversine/"""
        theta_rad: float = theta_deg * math.pi/180.0
        x_offset_m: float = radius_m * math.cos(theta_rad)
        y_offset_m: float = radius_m * math.sin(theta_rad)
        offset_lat = y_offset_m/EARTH_RADIUS * 180/math.pi
        offset_lon = x_offset_m/EARTH_RADIUS * 180/math.pi
        
        new_lon = self.longitude + offset_lon
        new_lat = self.latitude + offset_lat
        if inplace:
            self.longitude = new_lon
            self.latitude = new_lat
        return Coordinate(new_lon, new_lat)


def add_coordinates_to_rain_evap_nodes(
        model: Dict, dist: float = 7_000) -> Dict:
    """ Model transformation (add coordinates to nodes that do not have 
        coordinates)
    """
    # iterate through rain and evaporation nodes
    def _create_position_entry(coord: Coordinate) -> Dict:
        """ """
        return {"geographic": [coord.longitude, coord.latitude]}
    
    def _get_coordinate_from_node(node: Dict) -> Optional[Coordinate]:
        """ """
        try:
            position: Dict = node['position']
        except KeyError:
            return None
        return Coordinate(
            longitude=position['geographic'][0],
            latitude=position['geographic'][1])
    
    def _get_neighbouring_node(node_name: str, model: Dict) -> Optional[Dict]:
        """ NOTE: Only applies to nodes that only have either one downstream
        connection or one upstream connection """
        edges = copy.deepcopy(model['edges'])
        for edge in edges:
            try:
                edge.remove(node_name)
            except ValueError:
                continue
            else:
                neighbouring_node_name: str = edge[0]
                break
        for node in model['nodes']:
            if node['name'] == neighbouring_node_name:
                return node
        return None
            
    # Iterate through all the nodes
    for node in model['nodes']:
        if "position" not in node:
            # Add position based on the neighbouring node position
            node_name: str = node['name']
            neighbouring_node = \
                _get_neighbouring_node(node_name, model)
            if neighbouring_node is None:
                continue
            neighbouring_node_coord: Optional[Coordinate] = \
                _get_coordinate_from_node(neighbouring_node)
            if neighbouring_node_coord is None:
                continue
            node_coord = neighbouring_node_coord.offset_polar(
                radius_m=dist, theta_deg=random_degree())
            position_entry = _create_position_entry(node_coord)
            node['position'] = position_entry

    return model


def test_coordinates():
    """ """
    coord_input = Coordinate.from_list([97.4008, 19.5621])
    print(coord_input)
    offset_1 = {'radius_m': 0.0, 'theta_deg': 200.0}
    print(coord_input.offset_polar(**offset_1))
    offset_2 = {'radius_m': 7_000, 'theta_deg': 60}
    print(coord_input.offset_polar(**offset_2))


def main():
    """ """
    output_directory = get_package_file("../../outputs/models_with_coordinates")
    for _, model_files in model_files_per_basin.items():        
        for input_file in model_files:
            pywr_model: Dict = load_json(get_package_file(input_file))
            file_name = pathlib.Path(input_file).parts[-1]
            output_file = output_directory/file_name
            coord_transformation = Transformation(
                input_model=pywr_model, output_file=output_file)
            coord_transformation.apply_transformations(
                [add_coordinates_to_rain_evap_nodes])
            coord_transformation.save_output()


if __name__ == "__main__":
    main()
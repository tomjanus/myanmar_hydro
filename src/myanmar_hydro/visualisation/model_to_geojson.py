"""Module for a conversion pywr models in JSON format into GeoJSON files
representing model components and data"""
#  TODO: Add error handling, default coordinates, etc.
#  Make the code generic such that it considers all possibilities in which
#  nodes, parameters and recorders are linked
from __future__ import annotations
from typing import Dict, List, Tuple, Any, Iterable, Optional, Union, \
    ClassVar, Protocol
from enum import Enum, unique
from dataclasses import dataclass, field, asdict
import copy
import pathlib
import logging
import json
import geojson
from geojson import Point, Feature, FeatureCollection, LineString
from myanmar_hydro.app_logger import create_logger
from myanmar_hydro.utils import get_package_file


# Create a logger
logger = create_logger(logger_name=__name__)


@unique
class NodeType(Enum):
    INPUT = 'input'
    CATCHMENT = 'catchment'
    OUTPUT = 'output'
    RESERVOIR = 'reservoir'
    STORAGE = 'storage'
    LINK = 'link'
    RIVER = 'river'
    RIVERGAUGE = 'rivergauge'
    TURBINE = 'turbine'
    AGGREGATED = 'aggregatednode'


@unique
class ParameterType(Enum):
    DATAFRAME = "dataframeparameter"
    DATAFRAMESHORT = "dataframe"
    IRRWATREQ = "IrrigationWaterRequirement"
    MONTHLYPROF = "monthlyprofile"
    INTERPVOL = "interpolatedvolume"
    AGGREGATED = "aggregatedparameter"
    AGGREGATEDSHORT = "aggregated"
    CONST = "constant"
    RECORDERTHRESHOLD = "RecorderThreshold"
    HPTARGET = "HydropowerTargetParameter"
    CONTROLCURVE = "ControlCurveInterpolatedParameter"
    
    
@unique
class RecorderType(Enum):
    HP = "HydroPowerRecorder"
    ROLLINGMEAN = "RollingMeanFlowNodeRecorder"


# Paths and output folders relative to packages root folder/path
MODELS: List[Dict[str, str]] = [
        {"path": "../../models/sim_hp_recorders/Salween/Salween_pywr_base.json",
         "output_folder": "../../network_map/Salween"},
        {"path": "../../models/sim_hp_recorders/Sittaung/Sittaung_pywr_base.json",
         "output_folder": "../../network_map/Sittaung"},
        {"path": "../../models/sim_hp_recorders/Irrawaddy/Irrawaddy_pywr_base.json",
         "output_folder": "../../network_map/Irrawaddy"}]


class NodeAttrs(Protocol):
    """ """
    def get_attrs(self, node: Node) -> Dict:
        ...


@dataclass
class NonrecursiveNodeAttrs(NodeAttrs):
    """Interface for retrieving node attributes in a non-recursive manner"""
    list_of_attrs: ClassVar[List[str]]

    def get_attrs(self, node: Node) -> Dict:
        """Return node attributes"""
        attrs = copy.deepcopy(node.data)
        if not self.list_of_attrs:
            return attrs
        # get a list of attributes to be removed
        extra_attrs = list(sorted(set(attrs) - set(self.list_of_attrs)))
        for attr in extra_attrs:
            attrs.pop(attr)
        return attrs


@dataclass
class ReservoirNodeAttrs(NonrecursiveNodeAttrs):
    """Class for retrieving reservoir/storage node attributes"""
    list_of_attrs: ClassVar[List[str]] = [
        'name', 'type', 'min_volume', 'max_volume', 'comment']
    parameters: ParameterCollection

    def get_attrs(self, node: Node) -> Dict:
        attrs = super().get_attrs(node)
        # Get additional attributes from bathymetric parameters
        level_param = self.parameters.get_level_bathymetry(node.name)
        area_param = self.parameters.get_area_bathymetry(node.name)
        if level_param:
            attrs['min_level'] = level_param.min_level
            attrs['max_level'] = level_param.max_level
        if area_param:
            attrs['min_area'] = area_param.min_area
            attrs['max_area'] = area_param.max_area
        return attrs


@dataclass
class LinkNodeAttrs(NonrecursiveNodeAttrs):
    """Class for retrieving link/non-storage node attributes"""
    list_of_attrs: ClassVar[List[str]] = [
        'name', 'type', 'comment']


@dataclass
class TurbineNodeAttrs(NonrecursiveNodeAttrs):
    """Class for retrieving turbine node attributes"""
    list_of_attrs: ClassVar[List[str]] = [
        'name', 'type', 'comment']
    parameters: ParameterCollection
    recorders: RecorderCollection

    def get_attrs(self, node: Node) -> Dict:
        attrs = super().get_attrs(node)
        # Get the turbine parameter data
        try:
            # If target parameter found
            parameter_name = node.data["max_flow"]
            turbine_data = self.parameters.get_hp_information(parameter_name)
            if turbine_data:
                attrs['turbine_capacity'] = turbine_data.capacity
                attrs['turbine_efficiency'] = turbine_data.efficiency
                attrs['turbine_elevation'] = turbine_data.turbine_elevation
        except KeyError:
            # Look for hydropower recorder instead
            turbine_data = self.recorders.get_hp_information(node_name=node.name)
            if turbine_data:
                attrs['turbine_efficiency'] = turbine_data.efficiency
                attrs['turbine_elevation'] = turbine_data.turbine_elevation           
        return attrs


@dataclass
class Node:
    """Wrapper for Pywr node object data"""
    data: Dict[str, Any]
    default_coord: Tuple = field(default=(0.0, 0.0))  # Longitude , Latitude

    def get_field(self, field_name: str) -> Optional[Any]:
        """Find a value for a field given in field_name"""
        try:
            return self.data[field_name]
        except KeyError:
            logging.error('Field %s not found', field_name)
            return None

    @property
    def type(self) -> NodeType:
        """Get the node type"""
        type_str = self.data['type'].lower()
        if type_str == "link" and 'turbine' in self.name.lower():
            return NodeType("turbine")
        return NodeType(type_str)

    @property
    def name(self) -> str:
        """Get the node name"""
        return self.data['name']

    @property
    def comment(self) -> str:
        """Get the node comment"""
        try:
            return self.data['comment']
        except KeyError:
            return ""

    @property
    def latitude(self) -> float:
        """Get the node's latitude"""
        try:
            return self.data['position']['geographic'][1]
        except KeyError:
            logging.warning(
                "Latitude for node %s not found, using default value", 
                self.name)
            return self.default_coord[1]

    @property
    def longitude(self) -> float:
        """Get the node's longitude"""
        try:
            return self.data['position']['geographic'][0]
        except KeyError:
            logging.warning(
                "Longitude for node %s not found, using default value", 
                self.name)
            return self.default_coord[0]


@dataclass
class Edge:
    """Pywr Edge object, i.e. connection between to Node objects"""
    data: List[str]

    @property
    def upstream_node_name(self) -> str:
        """Get the name of the upstream node"""
        return self.data[0]

    @property
    def downstream_node_name(self) -> str:
        """Get the name of the downstream node"""
        return self.data[1]


@dataclass
class Parameter:
    """Pywr parameter object"""
    name: str
    data: Dict[str, Any]

    @property
    def type(self) -> Union[ParameterType, str]:
        """Get the Parameter type"""
        try:
            par_type = ParameterType(self.data['type'])
        except ValueError:
            par_type = self.data['type']
        return par_type
    
    @property
    def value(self) -> Optional[Any]:
        """ """
        try:
            return self.data['value']
        except KeyError:
            return None

    def is_level_bathymetry(self) -> bool:
        """Check if the parameter describes reservoir level bathymetric table"""
        return (self.type == ParameterType.INTERPVOL and 'level' in self.name)

    def is_area_bathymetry(self) -> bool:
        """Check if the parameter describes reservoir area bathymetric table"""
        return (self.type == ParameterType.INTERPVOL and 'area' in self.name)

    def is_irrigation_param(self) -> bool:
        """Check if the parameter describes irrigation water requirements"""
        return (self.type == ParameterType.IRRWATREQ)


@dataclass
class HPTargerParameter(Parameter):
    """Hydropower target parameter"""
    param_collection: ParameterCollection

    @property
    def turbine_elevation(self) -> float:
        """ """
        return self.data['turbine_elevation']

    @property
    def efficiency(self) -> float:
        """ """
        return self.data['efficiency']
    
    @property
    def capacity(self) -> Optional[Any]:
        """ """
        capacity = self.data['target']
        if not isinstance(capacity, str):
            return capacity
        capacity_param = self.param_collection.get_parameter(capacity)
        if capacity_param:
            return capacity_param.value
        return None


@dataclass
class LevelBathymetryParameter(Parameter):
    """Paramater describing reservoir level bathymetry"""
    node_name: str

    @property
    def min_level(self) -> float:
        """ """
        return min(self.data["values"])

    @property
    def max_level(self) -> float:
        """ """
        return max(self.data["values"])


@dataclass
class AreaBathymetryParameter(Parameter):
    """Paramater describing reservoir level bathymetry"""
    node_name: str

    @property
    def min_area(self) -> float:
        """ """
        return min(self.data["values"])

    @property
    def max_area(self) -> float:
        """ """
        return max(self.data["values"])


@dataclass
class Recorder:
    """Pywr parameter object"""
    name: str
    data: Dict[str, Any]

    @property
    def type(self) -> RecorderType:
        """Get the Recorder type"""
        try:
            rec_type = RecorderType(self.data['type'])
        except ValueError:
            rec_type = self.data['type']
        return rec_type


@dataclass
class HPRecorder(Recorder):
    """Hydropower target parameter"""
    recorder_collection: RecorderCollection

    @property
    def turbine_elevation(self) -> float:
        """ """
        return self.data['turbine_elevation']

    @property
    def efficiency(self) -> float:
        """ """
        return self.data['efficiency']


@dataclass
class RecorderCollection:
    """Collection of Recorder objects"""
    recorders: List[Recorder]

    def get_recorder(self, recorder_name: str) -> Optional[Recorder]:
        """Look through the list of recorders and return recorder matching
        the recorder name"""
        for recorder in self.recorders:
            if recorder.name == recorder_name:
                return recorder
        return None
    
    def get_hp_information(
            self, node_name: str) -> Optional[HPRecorder]:
        """Look through the list of recorders and return a HP recorder
        matching the node name"""
        for recorder in self.recorders:
            if recorder.type != RecorderType.HP.value:
                continue
            if recorder.data['node'] == node_name:
                return HPRecorder(
                    **asdict(recorder), recorder_collection=self)
        return None
    

@dataclass
class EdgeCollection:
    """Collection of Edge objects"""
    edges: List[Edge]
    current_: int = field(default=-1, init=False)

    def __iter__(self) -> EdgeCollection:
        return self

    def __next__(self) -> Edge:
        self.current_ += 1
        if self.current_ < len(self.edges):
            return self.edges[self.current_]
        raise StopIteration


@dataclass
class NodeCollection:
    """Collection of Node objects"""
    nodes: List[Node]

    def get_node(self, node_name: str) -> Optional[Node]:
        """This method takes a node_name as a str and returns the Node object 
        with the matching name attribute. If no matching Node is found, None 
        is returned."""
        for node in self.nodes:
            if node.name == node_name:
                return node
        return None

    def find_by_type(self, types: Iterable[NodeType]) -> NodeCollection:
        """Return node collection of nodes matching a given node type"""
        found_nodes = [node for node in self.nodes if node.type in types]
        return NodeCollection(found_nodes)

    def to_fc(self, attribute_getter: NodeAttrs) -> FeatureCollection:
        """Convert node collection in the list of nodes to geopandas
        FeatureCollection"""
        features: List[Feature] = []
        for node in self.nodes:
            node_data = attribute_getter.get_attrs(node)
            node_point = Point((node.longitude, node.latitude))
            features.append(
                Feature(geometry=node_point, properties=node_data))
        return FeatureCollection(features)


@dataclass
class ParameterCollection:
    """Collection of Parameter objects"""
    parameters: List[Parameter]

    def get_level_bathymetry(
            self, node_name: str) -> Optional[LevelBathymetryParameter]:
        """Return parameter representing reservoir's level bathymetric table"""
        for parameter in self.parameters:
            if parameter.is_level_bathymetry() and node_name in parameter.name:
                return LevelBathymetryParameter(
                    **asdict(parameter), node_name=node_name)
        return None

    def get_area_bathymetry(
            self, node_name: str) -> Optional[AreaBathymetryParameter]:
        """Return parameter representing reservoir's area bathymetric table"""
        for parameter in self.parameters:
            if parameter.is_area_bathymetry() and node_name in parameter.name:
                return AreaBathymetryParameter(
                    **asdict(parameter), node_name=node_name)
        return None

    def get_parameter(self, parameter_name: str) -> Optional[Parameter]:
        """Look through the list of parameters and return parameter matching
        the parameter name"""
        for parameter in self.parameters:
            if parameter.name == parameter_name:
                return parameter
        return None
    
    def get_hp_information(
            self, parameter_name: str) -> Optional[HPTargerParameter]:
        """Look through the list of parameters and return a HP target parameter
        matching the parameter name"""
        for parameter in self.parameters:
            if parameter.name == parameter_name:
                return HPTargerParameter(
                    **asdict(parameter), param_collection=self)
        return None


class GeoJSONSaver:
    """Class for saving geojson FeatureCollection objects to .geojson files"""

    @staticmethod
    def save(
            feature_collection: FeatureCollection, 
            file_name: pathlib.Path,
            folder_name: pathlib.Path = pathlib.Path("./")) -> None:
        """ """
        # TODO: Create folder structure if file_name path does not exist
        pathlib.Path(folder_name).mkdir(parents=True, exist_ok=True)
        full_name = folder_name / file_name
        with open(full_name, 'w', encoding='utf-8') as f:
            geojson.dump(feature_collection, f)


@dataclass
class PywrToGeoJson:
    """ """
    network: Dict = field(default_factory=dict)

    @classmethod
    def from_json(cls, file_path: Union[pathlib.Path, str]) -> PywrToGeoJson:
        """Load the pywr model from JSON"""
        with open(file_path, encoding="utf-8") as json_file:
            return cls(json.load(json_file))

    @property
    def edges(self) -> EdgeCollection:
        """Find all edges in the network"""
        return EdgeCollection(
            [Edge(edge_item) for edge_item in self.network['edges']])

    @property
    def parameters(self) -> ParameterCollection:
        """Find all parameters in the network"""
        return ParameterCollection(
            [Parameter(par_name, par_item) for par_name, par_item in 
                self.network['parameters'].items()])
        
    @property
    def recorders(self) -> RecorderCollection:
        """Find all Recorders in the network"""
        return RecorderCollection(
            [Recorder(par_name, par_item) for par_name, par_item in 
                self.network['recorders'].items()])

    @property
    def nodes(self) -> NodeCollection:
        """Find all nodes in the network"""
        return NodeCollection([Node(item) for item in self.network['nodes']])

    def get_edges_fc(self) -> FeatureCollection:
        """Create a geojson representation of network edges"""
        nodes = self.nodes
        features: List[Feature] = []      
        for edge in self.edges:
            up_node = nodes.get_node(node_name=edge.upstream_node_name)
            bottom_node = nodes.get_node(node_name=edge.downstream_node_name)
            if up_node and bottom_node:
                up_node_coords = (up_node.longitude, up_node.latitude)
                bottom_node_coords = (
                    bottom_node.longitude, bottom_node.latitude)
                edge = LineString([up_node_coords, bottom_node_coords])
                features.append(Feature(geometry=edge))
        feature_collection = FeatureCollection(features)
        return feature_collection
    
    def get_nodes_fc(
            self, types: Tuple[NodeType, ...], 
            attribute_getter: NodeAttrs) -> FeatureCollection:
        """Create a geojson representation of nodes of types given in 
        node_types"""
        return self.nodes.find_by_type(types=types).to_fc(attribute_getter)

    def get_reservoirs_fc(self) -> FeatureCollection:
        """Create a geojson representation of reservoir nodes"""
        _types: Tuple[NodeType, ...] = \
            (NodeType.RESERVOIR, NodeType.STORAGE)
        return self.get_nodes_fc(
            types=_types, 
            attribute_getter=ReservoirNodeAttrs(self.parameters))

    def get_inputs_fc(self) -> FeatureCollection:
        """Create a geojson representation of input nodes"""
        _types: Tuple[NodeType, ...] = \
            (NodeType.INPUT, NodeType.CATCHMENT)
        return self.get_nodes_fc(
            types=_types, attribute_getter=LinkNodeAttrs())

    def get_turbines_fc(self) -> FeatureCollection:
        """Create a geojson representation of turbine nodes"""
        _types: Tuple[NodeType, ...] = (NodeType.TURBINE,)
        return self.get_nodes_fc(
            types=_types, 
            attribute_getter=TurbineNodeAttrs(self.parameters, self.recorders))

    def get_outputs_fc(self) -> FeatureCollection:
        """Create a geojson representation of output nodes"""
        _types: Tuple[NodeType, ...] = (NodeType.OUTPUT,)
        return self.get_nodes_fc(
            types=_types, attribute_getter=LinkNodeAttrs())

    def get_links_fc(self) -> FeatureCollection:
        """Get standard nodes, such as links, rivergauges, etc."""
        _types: Tuple[NodeType, ...] = \
            (NodeType.LINK, NodeType.RIVER, NodeType.RIVERGAUGE)
        return self.get_nodes_fc(
            types=_types, attribute_getter=LinkNodeAttrs())


def model_to_geojson(model_path: pathlib.Path, output_folder: pathlib.Path) -> None:
    """Convert model to GeoJSON and save to output folder"""
    converter = PywrToGeoJson.from_json(model_path)
    # Get all edges
    edges = converter.get_edges_fc()
    # Get all nodes
    link_nodes = converter.get_links_fc()
    storage_nodes = converter.get_reservoirs_fc()
    input_nodes = converter.get_inputs_fc()
    output_nodes = converter.get_outputs_fc()
    turbine_nodes = converter.get_turbines_fc()
    # Save the data
    logger.info("Saving GeoJSON files to %s", output_folder.as_posix())
    GeoJSONSaver.save(
        edges, pathlib.Path('edges.geojson'),
        folder_name=output_folder)
    GeoJSONSaver.save(
        link_nodes, pathlib.Path('link_nodes.geojson'),
        folder_name=output_folder)
    GeoJSONSaver.save(
        storage_nodes, pathlib.Path('storage_nodes.geojson'),
        folder_name=output_folder)
    GeoJSONSaver.save(
        input_nodes, pathlib.Path('input_nodes.geojson'),
        folder_name=output_folder)
    GeoJSONSaver.save(
        output_nodes, pathlib.Path('output_nodes.geojson'),
        folder_name=output_folder)
    GeoJSONSaver.save(
        turbine_nodes, pathlib.Path('turbine_nodes.geojson'),
        folder_name=output_folder)


def create_geojson_files() -> None:
    """Create geojson files with model components and save them in the
    network_map directory"""
    for model in MODELS:
        model_path = get_package_file(model['path'])
        output_folder = get_package_file(model['output_folder'])
        model_to_geojson(model_path, output_folder)


if __name__ == "__main__":
    create_geojson_files()

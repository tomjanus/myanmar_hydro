""" Functionality for adding and removing parameters and recorders from pywr
models.

Operates on pywr models in a dict format, e.g. loaded from JSON files.
"""

from typing import Optional, Dict, List, Tuple, Protocol
import pathlib
import logging
import copy

# Set up module logger
logFormatter = logging.Formatter(fmt=' %(name)s :: %(levelname)s :: %(message)s')
loggerName = pathlib.Path(__file__).stem
logger = logging.getLogger(loggerName)
logger.setLevel(logging.DEBUG)
# create console handler
consoleHandler = logging.StreamHandler()
consoleHandler.setLevel(logging.WARNING)
consoleHandler.setFormatter(logFormatter)
# Add console handler to logger
logger.addHandler(consoleHandler)


class DictModifier(Protocol):
    """ """
    def __call__(self, input_data: Dict) -> Dict:
        ...


def split(input_dict: Dict) -> Tuple[str, Dict]:
    """Split a dictionary of a form key: dict_data into name and data"""
    name = next(iter(input_dict))
    data = input_dict[name]
    return name, data


def combine(name: str, data: Dict) -> Dict:
    """Create a dictionary from a string and a dictionary with data"""
    return {name: data}


class JSONModelBuilder:
    """ Facility for adding and removing parameters and recorders from a pywr
    model loaded from a JSON file."""
    def __init__(self, model: Dict, copy: bool = False):
        if copy:
            self.model = copy.deepcopy(model)
        else:
            self.model = model

    @staticmethod
    def _get_by_key(input_dict: Dict, key_value: str) -> Optional[Dict]:
        """ Finds a data structure in a dictionary by a key value. Used to find
            parameters and recorders in the pywr dictionary model
            representations.
        """
        for key, value in input_dict.items():
            if key == key_value:
                return {key: value}
        return None

    def get_parameter(self, parameter_name: str) -> Optional[Dict]:
        """Retrieve parameter by the parameter name"""
        return self._get_by_key(
            input_dict=self.model['parameters'], key_value=parameter_name)

    def get_recorder(self, recorder_name: str) -> Optional[Dict]:
        """Retrieve recorder by the recorder name"""
        return self._get_by_key(
            input_dict=self.model['recorders'], key_value=recorder_name)

    def get_node(self, node_name: str) -> Optional[Dict]:
        """Retrieve node by the node name"""
        for node in self.model['nodes']:
            try:
                iter_node_name = node['name']
            except KeyError:
                logger.error(
                    "Node %s does not contain the field `name`", str(node))
                continue
            else:
                if iter_node_name == node_name:
                    return node
                continue
        return None

    def get_edge(
            self, up_node_name: str, 
            down_node_name: str) -> Optional[List[str]]:
        """Retrieve edge from the upstream and the downstream node names"""
        for edge in self.model['edges']:
            if edge == [up_node_name, down_node_name]:
                return edge
        return None

    def remove_parameter(self, par_name: str) -> None:
        """ """
        try:
            self.model['parameters'].pop(par_name)
        except KeyError:
            logger.info("Parameter %s not found", par_name)

    def remove_recorder(self, rec_name: str) -> None:
        """ """
        try:
            self.model['recorders'].pop(rec_name)
        except KeyError:
            logger.info("Recorder %s not found", rec_name)

    def remove_node(self, node: Dict) -> None:
        """ """
        try:
            self.model['nodes'].remove(node)
        except ValueError:
            logger.info("Node %s not found", node['name'])

    def remove_edge(self, up_node_name: str, down_node_name: str) -> None:
        """ """
        try:
            self.model['edges'].remove([up_node_name, down_node_name])
        except ValueError:
            logger.info("Edge %s -> %s not found", up_node_name, down_node_name)

    def add_parameter(
            self, parameter: Dict, replace: bool = True) -> None:
        """ """
        par_name, _ = split(parameter)
        found_par = self.get_parameter(par_name)
        if not replace and found_par:
            logger.info(
                'Parameter %s already exists and cannot be replaced',
                par_name)
            return
        self.model['parameters'].update(copy.deepcopy(parameter))

    def add_recorder(
            self, recorder: Dict, replace: bool = True) -> None:
        """ """
        rec_name, _ = split(recorder)
        found_rec = self.get_recorder(rec_name)
        if not replace and found_rec:
            logger.info(
                'Recorder %s already exists and cannot be replaced',
                rec_name)
            return
        self.model['recorders'].update(copy.deepcopy(recorder))

    def add_node(self, node: Dict, replace: bool = True) -> None:
        """ """
        node_name = node['name']
        found_node = self.get_node(node_name)
        if not replace and found_node:
            logger.info(
                'Node %s already exists and cannot be replaced',
                node_name)
            return
        if found_node:
            self.model['nodes'].remove(found_node)
        self.model['nodes'].append(copy.deepcopy(node))

    def add_edge(
            self, up_node_name: str, down_node_name: str, 
            replace: bool = True) -> None:
        """ """
        found_edge = self.get_edge(up_node_name, down_node_name)
        if not replace and found_edge:
            logger.info(
                'Edge %s -> %s already exists and cannot be replaced',
                up_node_name, down_node_name)
            return
        self.model['edges'].append([up_node_name, down_node_name])
        
    def replace_node_in_edges(self, old_node_name: str, new_node_name: str) -> None:
        """ """
        for edge in self.model['edges']:
            for pos in range(0, 2):
                if edge[pos] == old_node_name:
                    edge[pos] = new_node_name

    def modify(
            self, input_data: Dict, modification_fun: DictModifier) -> Dict:
        """ """
        return modification_fun(input_data)
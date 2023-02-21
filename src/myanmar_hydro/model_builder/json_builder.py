""" Functionality for adding and removing parameters and recorders from pywr
models.

Operates on pywr models in a dict format, e.g. loaded from JSON files.
"""

from typing import Optional, Dict, Any


class JSONModelBuilder:
    """ Facility for adding and removing parameters and recorders from a pywr
    model loaded from a JSON file."""
    def __init__(self, model: dict):
        self.model = model

    @staticmethod
    def _find_by_key(input_dict: dict, key_value: str) -> Optional[dict]:
        """ Finds a data structure in a dictionary by a key value. Used to find
            parameters and recorders in the pywr dictionary model
            representations.
        """
        for key, value in input_dict.items():
            if key == key_value:
                return value
        return None
    
    def find_parameter(self, parameter_name: str) -> Optional[Dict]:
        """ """
        for par_name, par_dict in self.model['parameters'].items():
            if par_name == parameter_name:
                return par_dict
        return None

    def add_parameter(
            self, parameter: dict, replace: bool = True) -> None:
        """ """
        par_name = next(iter(parameter))
        if replace is False:
            found_par = self._find_by_key(self.model['parameters'], par_name)
            if found_par:
                print(f'Parameter {par_name} already exists and cannot be replaced')
                return None
        self.model['parameters'].update(**parameter.copy())
        return None

    def add_recorder(
            self, recorder: dict, replace: bool = True) -> None:
        """ """
        rec_name = next(iter(recorder))
        if replace is False:
            found_par = self._find_by_key(self.model['recorders'], rec_name)
            if found_par:
                print(f'Recorder {rec_name} already exists and cannot be replaced')
                return None
        self.model['recorders'].update(**recorder.copy())
        return None

    def remove_parameter(self, par_name: str) -> Any:
        """ """
        return self.model['parameters'].pop(par_name, None)

    def remove_recorder(self, rec_name: str) -> Any:
        """ """
        return self.model['recorders'].pop(rec_name, None)

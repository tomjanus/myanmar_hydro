""" """
from typing import Dict, List, Protocol
import pathlib
from dataclasses import dataclass, field
import copy
from myanmar_hydro.utils import save_to_json


model_files_per_basin: Dict[str, List[str]] = {
    "Irrawaddy": [
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_base.json",
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_climate_hms.json",
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_climate_southampton_new_Kc.json",
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_climate_southampton_old_Kc.json",
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_historical_hms.json",
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_historical_southampton_new_Kc.json",
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_historical_southampton_old_Kc.json"],
    "Salween": [
        "../../models/pywr/Salween/Salween_pywr_base.json",
        "../../models/pywr/Salween/Salween_pywr_climate_southampton_new_Kc.json",
        "../../models/pywr/Salween/Salween_pywr_historical_southampton_new_Kc.json"],
    "Sittaung": [
        "../../models/pywr/Sittaung/Sittaung_pywr_base.json",
        "../../models/pywr/Sittaung/Sittaung_pywr_climate_southampton_new_Kc.json",
        "../../models/pywr/Sittaung/Sittaung_pywr_historical_southampton_new_Kc.json"]
}


class TransformationFun(Protocol):
    """ """
    def __call__(self, input_model: Dict, *args, **kwargs) -> Dict:
        ...


class PartialTransformationFun(Protocol):
    """ """
    def __call__(self, input_model: Dict) -> Dict:
        ...


@dataclass
class Transformation:
    """ """
    input_model: Dict = field(repr=False)
    output_model: Dict = field(init=False, repr=False, default_factory=dict)
    output_file: pathlib.Path
    
    def apply_transformations(
            self, transformations: List[PartialTransformationFun]) -> None:
        """Convert a pywr model into a (valid) updated pywr model"""
        self.output_model = copy.deepcopy(self.input_model)
        for transformation in transformations:
            transformation(self.output_model)

    def save_output(self) -> None:
        """ """
        pathlib.Path(self.output_file.parent).mkdir(parents=True, exist_ok=True)
        save_to_json(self.output_file, self.output_model)
        

if __name__ == "__main__":
    ...
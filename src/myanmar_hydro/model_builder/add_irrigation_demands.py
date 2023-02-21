""" """
from typing import Dict, Optional, Union, List
from myanmar_hydro.utils import get_package_file, read_config
from myanmar_hydro.model_builder.network_transformations import (
    model_files_per_basin, Transformation)
from myanmar_hydro.model_builder.json_builder import JSONModelBuilder
from myanmar_hydro.model_builder.create_parameters import (
    create_irrigation_water_requirement_parameter)


def main() -> None:
    """ """
    def _evap_from_node(node_name: str) -> str:
        return "__" + node_name + "__:evaporation"
    
    def _rain_from_node(node_name: str) -> str:
        return "__" + node_name + "__:rain"
        
    # Get the crop database url
    
    # For each irrigation point the following steps need to be undertaken:
    # Load configuration file with all of the irrigation scheme parameters
    irrigation_config: Dict = read_config(
        get_package_file("config/irrigation_demand_config.yaml"))
    irrigation_scheme_param: Dict = read_config(
        get_package_file("config/crops/pywr_irrigation_crop_composition.json"))
    crop_coefficients: Dict = read_config(
        get_package_file("config/crops/pywr_irrigation_Kc.json"))
    # Iterate through irrigations per basin
    for basin, irrigation_list in irrigation_config.items():
        # Iterate through models for each basin
        for model_file in model_files_per_basin[basin]:
            model: Dict = read_config(get_package_file(model_file))
            # Find the irrigation demand node
            model_builder = JSONModelBuilder(model)
            # iterate through irrigations
            for irrigation in irrigation_list:
                irrigation_name: str = irrigation['name']
                max_flow_par_name: str = irrigation['max_flow']
                rain_et_node: str = irrigation['rain_et']
                irrig_max_flow_par: Optional[Dict] = \
                    model_builder.find_parameter(max_flow_par_name)
                if not irrig_max_flow_par:
                    print(f"Parameter {max_flow_par_name} not found")
                    continue
                # Collect information for the custom irrigation demand parameter
                par_name: str = max_flow_par_name
                area: float = irrigation_scheme_param[irrigation_name]['area']
                crop_composition: Dict = \
                    irrigation_scheme_param[irrigation_name]['composition']
                crop_db_url: str = "../../../model_inputs/crop_parameters.json"
                rainfall_par: Union[str, Dict] = _rain_from_node(rain_et_node)
                et_par: Union[str, Dict] = _evap_from_node(rain_et_node)
                crop_coeff: List[float] = crop_coefficients[irrigation_name]
                # Construct custom irrigation demand parameter
                wat_req_par = create_irrigation_water_requirement_parameter(
                    par_name, area, crop_composition, crop_db_url, 
                    rainfall_par, et_par, crop_coeff)
                print(wat_req_par)
            

if __name__ == '__main__':
    main()

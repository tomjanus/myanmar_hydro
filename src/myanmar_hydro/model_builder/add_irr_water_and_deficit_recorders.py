"""Script used once to add two types of recorders to all irrigation abstraction
points: (a) numpy_array_recorder, numpy_array_deficit_recorder.

TODO: Convert this script together with `add_rivergauge_flow_recorders.py`
to more generalizable code for future use.
"""
from typing import List
import pathlib
from myanmar_hydro.model_builder.create_recorders import (
    create_numpy_array_recorder, create_node_deficit_recorder)
from myanmar_hydro.model_builder.json_builder import JSONModelBuilder
from myanmar_hydro.utils import (
    get_package_file, load_json, save_to_json, read_config)


def _extract_abstraction_nodes(irrig_config: dict, basin: str) -> List[str]:
    """List abstraction nodes from config, for a given river basin"""
    irrigations: List[str] = irrig_config[basin]
    abstr_nodes = [irrig['name'] for irrig in irrigations]
    return abstr_nodes


river_basins = [
    "Irrawaddy", "Irrawaddy", "Irrawaddy", "Irrawaddy", "Irrawaddy", 
    "Irrawaddy", "Irrawaddy", "Salween", "Salween", "Salween", "Sittaung",
    "Sittaung", "Sittaung"]


input_model_files = [
    "../../outputs/final_no_recorders/Irrawaddy_pywr_base.json",
    "../../outputs/final_no_recorders/Irrawaddy_pywr_climate_hms.json",
    "../../outputs/final_no_recorders/Irrawaddy_pywr_climate_southampton_new_Kc.json",
    "../../outputs/final_no_recorders/Irrawaddy_pywr_climate_southampton_old_Kc.json",
    "../../outputs/final_no_recorders/Irrawaddy_pywr_historical_hms.json",
    "../../outputs/final_no_recorders/Irrawaddy_pywr_historical_southampton_new_Kc.json",
    "../../outputs/final_no_recorders/Irrawaddy_pywr_historical_southampton_old_Kc.json",
    "../../outputs/final_no_recorders/Salween_pywr_base.json",
    "../../outputs/final_no_recorders/Salween_pywr_climate_southampton_new_Kc.json",
    "../../outputs/final_no_recorders/Salween_pywr_historical_southampton_new_Kc.json",
    "../../outputs/final_no_recorders/Sittaung_pywr_base.json",
    "../../outputs/final_no_recorders/Sittaung_pywr_climate_southampton_new_Kc.json",
    "../../outputs/final_no_recorders/Sittaung_pywr_historical_southampton_new_Kc.json"
]


output_model_files = [
    "../../outputs/final_with_recorders/Irrawaddy_pywr_base.json",
    "../../outputs/final_with_recorders/Irrawaddy_pywr_climate_hms.json",
    "../../outputs/final_with_recorders/Irrawaddy_pywr_climate_southampton_new_Kc.json",
    "../../outputs/final_with_recorders/Irrawaddy_pywr_climate_southampton_old_Kc.json",
    "../../outputs/final_with_recorders/Irrawaddy_pywr_historical_hms.json",
    "../../outputs/final_with_recorders/Irrawaddy_pywr_historical_southampton_new_Kc.json",
    "../../outputs/final_with_recorders/Irrawaddy_pywr_historical_southampton_old_Kc.json",
    "../../outputs/final_with_recorders/Salween_pywr_base.json",
    "../../outputs/final_with_recorders/Salween_pywr_climate_southampton_new_Kc.json",
    "../../outputs/final_with_recorders/Salween_pywr_historical_southampton_new_Kc.json",
    "../../outputs/final_with_recorders/Sittaung_pywr_base.json",
    "../../outputs/final_with_recorders/Sittaung_pywr_climate_southampton_new_Kc.json",
    "../../outputs/final_with_recorders/Sittaung_pywr_historical_southampton_new_Kc.json"
]


def main() -> None:
    """ """
    irrigation_config = read_config(
        get_package_file("config/irrigation_demand_config.yaml"))
    for basin, input_file, output_file in zip(
            river_basins, input_model_files, output_model_files):
        # Convert paths to pathr relative to package root folder
        input_file = get_package_file(input_file)
        output_file = get_package_file(output_file)
        model_json = load_json(input_file)
        # Create the JSON builder object
        model_builder = JSONModelBuilder(model_json)
        # Get the list of agricultural demand nodes from config
        agri_demand_nodes = _extract_abstraction_nodes(
            irrigation_config, basin)
        # Create recorder entries
        for agri_demand_node in agri_demand_nodes:
            flow_recorder_name: str = ":".join([agri_demand_node, "flow"])
            flow_deficit_recorder_name: str = ":".join(
                [agri_demand_node, "flow_deficit"])
            flow_recorder: dict = create_numpy_array_recorder(
                flow_recorder_name, agri_demand_node)
            flow_deficit_recorder: dict = create_node_deficit_recorder(
                flow_deficit_recorder_name, agri_demand_node)
            # Add both recorders to the model_json
            model_builder.add_recorder(flow_recorder, replace=True)
            model_builder.add_recorder(flow_deficit_recorder, replace=True)  
        save_to_json(pathlib.Path(output_file), model_json)     


if __name__ == "__main__":
    main()

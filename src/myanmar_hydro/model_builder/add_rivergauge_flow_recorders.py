"""Script used once to find rivergauge flows for setting up MEF conditions
for irrigation abstractions from rivers."""
from typing import List
import pathlib
from myanmar_hydro.model_builder.create_recorders import create_numpy_array_recorder
from myanmar_hydro.model_builder.json_builder import JSONModelBuilder
from myanmar_hydro.utils import (
    get_package_file, load_json, save_to_json, read_config)


def _extract_rivergauge_nodes(irrig_config: dict, basin: str) -> List[str]:
    """ """
    irrigations: List[str] = irrig_config[basin]
    river_gauges = [list(irrig.values())[0]['rivergauge']
                    for irrig in irrigations if
                    list(irrig.values())[0]['rivergauge'] is not None]
    return river_gauges


def main() -> None:
    """ """
    irrigation_config = read_config(
        get_package_file("config/irrigation_demand_config.yaml"))
    river_basins = ["Irrawaddy", "Salween", "Sittaung"]
    input_model_files = [
        "outputs/Irrawaddy_pywr_historical_southampton_new_Kc.json",
        "outputs/Salween_pywr_historical_southampton_new_Kc.json",
        "outputs/Sittaung_pywr_historical_southampton_new_Kc.json"
    ]
    output_model_files = [
        "outputs/Irrawaddy_pywr_historical_southampton_new_Kc_rivergauge_flows.json",
        "outputs/Salween_pywr_historical_southampton_new_Kc_rivergauge_flows.json",
        "outputs/Sittaung_pywr_historical_southampton_new_Kc_rivergauge_flows.json"
    ]

    for basin, input_file, output_file in zip(
            river_basins, input_model_files, output_model_files):
        model_json = load_json(pathlib.Path(input_file))
        # Create the JSON builder object
        model_builder = JSONModelBuilder(model_json)
        # Get the list of rivargauge nodes from config
        rivergauge_nodes: List[str] = _extract_rivergauge_nodes(
            irrigation_config, basin)
        # Create recorder entries
        for rivergauge_node in rivergauge_nodes:
            recorder_name: str = ":".join([rivergauge_node, "flow"])
            recorder: dict = create_numpy_array_recorder(
                recorder_name, rivergauge_node)
            # Add recorder to the model_json
            model_builder.add_recorder(recorder, replace=True)
        save_to_json(pathlib.Path(output_file), model_json)


if __name__ == "__main__":
    main()

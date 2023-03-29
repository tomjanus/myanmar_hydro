"""Creator of scenario config files for running Pywr models describing systems
at different stages of infrastructure development."""
from typing import List, Dict, Optional, Any, Literal
import pathlib
from dataclasses import dataclass, field
from myanmar_hydro.utils import read_config, get_package_file, save_to_yaml


# Custom exceptions
class InconsistentData(Exception):
    """Exception raised in case data consistency check does not return True"""


# Folder in which pywr model scenarios are located
SCENARIO_FOLDER: pathlib.Path = get_package_file('../../scenarios2')
# Location of the dam configuration file that stores information about
# dam types and parameters for each dam in the Pywr model.
DAM_CONFIG: pathlib.Path = get_package_file('config/dam_config.toml')
# List of all the dams (per basin) in Pywr models
DAM_LIST: pathlib.Path = get_package_file('config/hp_dam_list.yaml')


# Crate custom type aliases
DamStatus = Literal['on', 'off']
PywrDamName = str
RiverBasin = str


@dataclass
class SingleModelPywrScenarioData:
    """Pywr scenario description"""
    data: List[Dict[PywrDamName, DamStatus]] = field(default_factory=list)
    name: Optional[str] = None

    def add_dam_and_status(
            self, dam_name: PywrDamName, dam_status: DamStatus) -> None:
        """ """
        self.data.append({dam_name: dam_status})

    def save_to_yaml(self, output_path: pathlib.Path) -> None:
        """Save pywr dam scenario to a yaml file"""
        save_to_yaml(data=self.data, file_path=output_path)


@dataclass
class MultiModelPywrScenarioData:
    """Pywr scenario description for multi basin pywr models"""
    data: Dict[RiverBasin, SingleModelPywrScenarioData] = \
        field(default_factory=dict)
    name: Optional[str] = None

    def add_scenario(
            self, river_basin: RiverBasin, 
            dam_scenario: SingleModelPywrScenarioData) -> None:
        """ """
        self.data[river_basin] = dam_scenario

    def save_to_yaml(self, output_path: pathlib.Path) -> None:
        """San, dam multibasin dam scenario to a yaml file"""
        sc_for_save = {
            basin: scenario.data for (basin, scenario) in self.data.items()}
        save_to_yaml(data=sc_for_save, file_path=output_path)


@dataclass
class PresetScenarioConfig:
    """Configures dams that are set to on/active in a scenario based
    on the information about their type and developmetn status"""
    sc_name: str
    incl_types: List[str]
    incl_statuses: List[str]


class MultiBasinPywrScenarioFileCreator:
    """Check data consistency and generate scanario YAML files from 
    dam configuration files crating for the pywr model(s)."""

    def __init__(
            self, 
            dam_config: Optional[Dict[PywrDamName, Any]] = None,
            dam_list: Optional[Dict[RiverBasin, List[PywrDamName]]] = None) -> None:
        """Initialize ScenarioFileCreator from dam configuration and dam list
        objects. If None, initialize from config files.
        """
        if dam_list is None:
            self.dams_by_basin: Dict[RiverBasin, List[PywrDamName]] = \
                read_config(DAM_LIST)
        else:
            self.dams_by_basin = dam_list
        if dam_config is None:
            self.dam_data: Dict[PywrDamName, Any] = \
                read_config(DAM_CONFIG)
        else:
            self.dam_data = dam_config      
        if not self.is_data_consistent:
            raise InconsistentData(
                "Lists of dam names across data sources do not match")

    @property
    def is_data_consistent(self) -> bool:
        """Check if the lists of dams in both data sources are equal"""
        return bool(self._dams_from_list() == self._dams_from_config())

    def _dams_from_list(self) -> Dict[str, List[str]]:
        """ """
        for _, dam_list in self.dams_by_basin.items():
            dam_list.sort()
        return self.dams_by_basin

    def _dams_from_config(self) -> Dict[str, List[str]]:
        """ """
        basin_dam_dict: Dict[str, List[str]] = {}
        for dam_name, data in self.dam_data.items():
            basin = data['model']
            if basin not in basin_dam_dict:
                basin_dam_dict[basin] = [dam_name]
            else:
                basin_dam_dict[basin].append(dam_name)
        for basin, names in basin_dam_dict.items():
            names.sort()
        return basin_dam_dict

    def batch_config_to_sc_files(
            self, sc_config_list: List[PresetScenarioConfig]) -> None:
        """Create preset scenarios from a list of scenario configurations."""
        for sc_config in sc_config_list:
            scenario_file = '.'.join([sc_config.sc_name, 'yaml'])
            self.config_to_sc_file(
                file_name=scenario_file,
                sc_config=sc_config)

    def config_to_sc_file(
            self, file_name: str, sc_config: PresetScenarioConfig) -> None:
        """Creates a yaml file describing a dam porfolio, i.e. dams that are
        operational in the water resources models.

        Args:
            file_name: name of the yaml output file with dam scenario
            sc_config: scenario (porftolio) specification
        """
        multibasin_sc = MultiModelPywrScenarioData()
        for basin, list_of_dams in self.dams_by_basin.items():
            single_sc = SingleModelPywrScenarioData()
            for dam_name in list_of_dams:
                # Existing and under construction dams added automatically
                if self.dam_data[dam_name]['status2'] in ['E', 'C']:
                    single_sc.add_dam_and_status(dam_name, 'on')
                    continue
                if sc_config.incl_statuses is not None:
                    if self.dam_data[dam_name]['status2'] not in \
                            sc_config.incl_statuses:
                        single_sc.add_dam_and_status(dam_name, 'off')
                        continue
                else:
                    pass
                if sc_config.incl_types is not None:
                    if self.dam_data[dam_name]['type'].lower() not in \
                            [type.lower() for type in sc_config.incl_types]:
                        single_sc.add_dam_and_status(dam_name, 'off')
                        continue
                else:
                    pass
                single_sc.add_dam_and_status(dam_name, 'on')
            multibasin_sc.add_scenario(basin, single_sc)
        multibasin_sc.save_to_yaml(SCENARIO_FOLDER / file_name)


def create_scenarios_for_mya_case_study() -> None:
    """Creates scenario configuration objects and saves them to YAML scenario
    files
    """
    all_scenario_cfg = PresetScenarioConfig(
        sc_name="all",
        incl_types=["S", "RoR"],
        incl_statuses=["E", "C", "P", "I"])
    ex_constr_scenario_cfg = PresetScenarioConfig(
        sc_name="existing_and_construction",
        incl_types=["S", "RoR"],
        incl_statuses=["E", "C"])
    ex_constr_planned_ror_scenario_cfg = PresetScenarioConfig(
        sc_name="existing_construction_and_planned_ror",
        incl_types=["RoR"],
        incl_statuses=["E", "C", "P"])
    ex_constr_planned_scenario_cfg = PresetScenarioConfig(
        sc_name="existing_construction_and_planned",
        incl_types=["S", "RoR"],
        incl_statuses=["E", "C", "P"])
    ex_constr_planned_ident_ror_scenario_cfg = PresetScenarioConfig(
        sc_name="existing_construction_planned_ident_ror",
        incl_types=["RoR"],
        incl_statuses=["E", "C", "P", "I"])    
    scenarios_to_create: List[PresetScenarioConfig] = [
        all_scenario_cfg, ex_constr_scenario_cfg,
        ex_constr_planned_ror_scenario_cfg, ex_constr_planned_scenario_cfg,
        ex_constr_planned_ident_ror_scenario_cfg]
    sc_creator = MultiBasinPywrScenarioFileCreator()
    # Create configuration YAML files
    sc_creator.batch_config_to_sc_files(scenarios_to_create)


if __name__ == '__main__':
    #scenario = MultiModelPywrScenarioData()
    create_scenarios_for_mya_case_study()
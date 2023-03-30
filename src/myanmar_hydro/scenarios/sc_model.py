"""Protocol for a model class that enables configurable investment/infrastructure
option analysis"""
from typing import Protocol, Optional, List, Dict
from dataclasses import dataclass
import pathlib
import pandas as pd
import pywr
from pywr.core import Model
from myanmar_hydro.scenarios.inv_scenario import InvestmentScenario
from myanmar_hydro.dam_model.pywr_dams import PywrDamCollection, PywrDB
from myanmar_hydro.dam_model.template import ONOFFStatus
from myanmar_hydro.app_logger import create_logger
from myanmar_hydro.utils import get_package_file


# Create a logger
logger = create_logger(logger_name=__name__)

DamName = str
DamTextStatus = str


class StatusNotSupportedException(Exception):
    """Custom exception raised if status set for an asset is not supported"""


class ScenarioModel(Protocol):
    """Interface for models that enable switching investments on and off"""

    def apply_scenario(self, scenario: InvestmentScenario) -> None:
        """Apply scenario to the model"""

    def switch_on(
            self, asset_name: str) -> None:
        """Switch an asset on within a model"""

    def switch_off(
            self, asset_name: str) -> None:
        """Switch an asset off within a model"""

    def reset_to_default(self, default_config: Dict) -> None:
        """Reset the model to the default state"""

    def run(self) -> None:
        """Run the model"""


@dataclass
class PywrHPScenarioModel:
    """Wrapper for a pywr model allowing setting model components on/off
    Only support hydroelectric dams as assets"""
    model: pywr.core.Model
    master_data: PywrDamCollection
    name: Optional[str] = None

    @property
    def storage_nodes(self) -> List[pywr.nodes.Storage]:
        """ """
        return [node for node in self.model.nodes if
                isinstance(node, pywr.nodes.Storage)]

    @property
    def storagenode_names(self) -> List[str]:
        """Return a list of names of storage nodes in the model"""
        return [node.name for node in self.storage_nodes]

    def _get_node(self, name: str) -> Optional[pywr.nodes.Node]:
        """Find node by name"""
        for node in self.model.nodes:
            if node.name == name:
                return node
        return None
    
    def _get_parameter(
            self, field_name: str,
            field_value: str,
            keyword: str,
            par_type: Optional[str] = None) -> Optional[pywr.parameters.Parameter]:
        """Finds parameter by type, field name and field value"""
        for parameter in self.model.parameters:
            name = getattr(parameter, 'name', "")
            if name is None or keyword not in name:
                continue
            if par_type is not None:
                # Check type
                if not type(parameter).__name__ == par_type:
                    continue
            if getattr(parameter, field_name).name == field_value:
                return parameter
        return None

    def _get_hp_recorder(
            self, elev_par_name: str) -> Optional[pywr.recorders.Recorder]:
        """ """
        for recorder in self.model.recorders:
            if not type(recorder).__name__ == "HydropowerRecorder":
                continue
            if recorder.water_elevation_parameter.name == elev_par_name:
                return recorder
        return None
    
    def to_dataframe(self) -> pd.DataFrame:
        """Wrapper method for pywr's to_dataframe"""
        return self.model.to_dataframe()

    # Interface methods

    def apply_scenario(self, scenario: InvestmentScenario) -> None:
        """Sets the scenario in the pywr model"""
        for dam_name, dam_status in scenario.config.items():
            if dam_status in [ONOFFStatus.OFF, ONOFFStatus.UNKNOWN]:
                self.switch_off(dam_name)
            else:
                self.switch_on(dam_name)
        
    def switch_on(self, dam_name: str) -> None:
        """Sets the scenario in the pywr model: switches a specified dam ON"""
        # Find default values for restoring model parameters
        dam_data = self.master_data.find_by_name(dam_name)
        if dam_data is None:
            logger.warning(
                "No data for restoring %s's status available.", dam_name)
            return
        if dam_data.onoff_status == ONOFFStatus.ON:
            logger.info("Dam %s is already ON", dam_name)
            return
        default_max_volume = dam_data.max_volume
        default_init_volume = dam_data.initial_volume
        default_efficiency = dam_data.turbine_efficiency
        # Find the reservoir node in the pywr model that represent the dam being
        # switched on
        reservoir_node = self._get_node(name=dam_name)
        if reservoir_node is None:
            logger.warning(
                "Unable to switch dam %s ON. Not found.", dam_name)
            return
        # 1. Find elevation parameter linked to the storage node
        elev_par = self._get_parameter(
            field_name="_node",
            keyword="level",
            field_value=dam_name,
            par_type='InterpolatedVolumeParameter')
        if elev_par is None:
            logger.warning(
                "Unable to switch dam %s. ON. No elev. parameter found.",
                dam_name)
            return
        hp_recorder = self._get_hp_recorder(elev_par_name=elev_par.name)
        if hp_recorder is None:
            logger.warning(
                "Unable to switch dam %s ON. No HP recorded found.",
                dam_name)
            return
        # Restore defaults (turn dam on)
        reservoir_node.initial_volume = default_init_volume
        reservoir_node.max_volume = default_max_volume
        hp_recorder.efficiency = default_efficiency
        # Update dam status to ON
        dam_data.switch_on()
        logger.info("Dam %s has been switched ON", dam_name)

    def switch_off(self, dam_name: str) -> None:
        """Switch the dam off, skip if dam is already off. Update model and
        then update status."""
        # Find default values for restoring model parameters
        dam_data = self.master_data.find_by_name(dam_name)
        if dam_data is None:
            logger.warning(
                "No data for restoring %s's status available.", dam_name)
            return
        if dam_data.onoff_status == ONOFFStatus.OFF:
            logger.info("Dam %s is already OFF", dam_name)
            return
        # Find the reservoir node in the pywr model that represent the dam being
        # switched on
        reservoir_node = self._get_node(name=dam_name)
        if reservoir_node is None:
            logger.warning(
                "Unable to switch dam %s OFF. Not found.", dam_name)
            return
        # Get reservoir's max and initial volumes
        max_volume = getattr(reservoir_node, "max_volume")
        initial_volume = getattr(reservoir_node, "initial_volume")
        # 1. Find elevation parameter linked to the storage node
        elev_par = self._get_parameter(
            field_name="_node",
            keyword="level",
            field_value=dam_name,
            par_type='InterpolatedVolumeParameter')
        if elev_par is None:
            logger.warning(
                "Unable to switch dam %s. OFF. No elev. parameter found.",
                dam_name)
            return
        # 2. Find HP recorder and set the efficiency to zero
        # (or alternatively turbine elev to a very large number)
        hp_recorder = self._get_hp_recorder(
            elev_par_name=elev_par.name)
        if hp_recorder is None:
            logger.warning(
                "Unable to switch dam %s OFF. No HP recorded found.",
                dam_name)
            return
        efficiency = hp_recorder.efficiency
        # Check if the quantities read off the pywr model align with data 
        # in the dams collection
        is_max_vol_ok = (max_volume == dam_data.max_volume)
        is_init_vol_ok = (initial_volume == dam_data.initial_volume)
        is_efficiency_ok = (efficiency == dam_data.turbine_efficiency)
        if not all([is_max_vol_ok, is_init_vol_ok, is_efficiency_ok]):
            logger.warning("Pywr data does not align with dam collection data")
        # Turn dam off
        reservoir_node.max_volume = reservoir_node.min_volume
        reservoir_node.initial_volume = reservoir_node.min_volume
        hp_recorder.efficiency = 0.0
        # Update dam status to OFF
        dam_data.switch_off()
        logger.info("Dam %s has been switched OFF", dam_name)

    def reset_to_default(
            self, default_config: Dict[DamName, ONOFFStatus]) -> None:
        """Reset the dam collection to the default state"""
        self.master_data.set_statuses(default_config)

    def reload_model(self, model_file: pathlib.Path) -> None:
        """
        Reloads the model from file, e.g. for resetting to default values
        """
        self.model = pywr.core.Model.load(model_file.as_posix())

    def run(self) -> None:
        """Run the model"""
        self.model.run()


def test_scenarios() -> None:
    """ """
    # Load a scenarios from file (stores information about dam names and statuses)
    sc1 = InvestmentScenario.from_file(
        file_name=get_package_file('../../scenarios/existing_construction_and_planned_ror.yaml'),
        key="Irrawaddy")
    sc_all = InvestmentScenario.from_file(
        file_name=get_package_file('../../scenarios/all.yaml'),
        key="Irrawaddy")
    print(sc1.assets)
    print(sc_all.assets)
    # Load a pywr model to work on
    irrawaddy_model_path = \
        "../../models/pywr/Irrawaddy/Irrawaddy_pywr_historical_hms.json"
    irrawaddy_model = Model.load(
        get_package_file(irrawaddy_model_path).as_posix())
    # Build a pywr model db for creating dam collection object
    pywr_db = PywrDB.from_file(
        file=pathlib.Path(get_package_file(irrawaddy_model_path)))
    # Create a dam collection
    dam_collection = PywrDamCollection.from_db(
        pywr_names=sc1.assets, dam_db=pywr_db)
    # Set dam statuses on dam collection from scenarios
    dam_collection.apply_scenario(sc1)
    print("Default scenario (ALL ON)")
    for dam in dam_collection:
        print(dam.name, dam.onoff_status)
    dam_collection.apply_scenario(sc_all)
    print("Existing construction and planned scenario")
    for dam in dam_collection:
        print(dam.name, dam.onoff_status)
    sc_model = PywrHPScenarioModel(
        model=irrawaddy_model, master_data=dam_collection)
    sc_model.apply_scenario(scenario=sc1)
    sc_model.run()
    df = sc_model.model.to_dataframe()
    df.to_excel("test_output.xlsx")
    sc_model.apply_scenario(scenario=sc_all)
    sc_model.run()
    df = sc_model.model.to_dataframe()
    df.to_excel("test_output_all.xlsx")
if __name__ == "__main__":
    test_scenarios()
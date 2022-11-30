"""Wrapper for a pywr model that provides some querying capabilities
required for setting different dam portolio configuraitons.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path
import pywr
from pywr.core import Model
from myanmar_hydro.utils import get_package_file
from myanmar_hydro.scenarios.dam_scenario import (
    Scenario, ModelBasin, DamStatus, DamType, ReservoirNotFound)

StorageNode = pywr.nodes.Storage
APPLICATION_NAME = "myanmar_hydro"


@dataclass
class ScenarioSetter:
    """ """
    pywr_model: PyWrModelWrapper
    scenario: Scenario
    defaults: dict = field(init=False, repr=False, default_factory=dict)
    current_status: dict = field(init=False, default_factory=dict)

    def __post_init__(self):
        """Initializes current_status that tracks status settings in the
        PyWr model"""
        init_statuses = self.scenario.portfolio[self.pywr_model.basin]
        # TODO: Ship models with dam statuses if some models come originall
        # with dams switched off.
        self.current_status = {
            dam_name: DamStatus.ON for dam_name in init_statuses}

    @property
    def basin(self) -> ModelBasin:
        """ """
        return self.pywr_model.basin

    def switch_on(self, dam_name: str) -> None:
        """Sets the scenario in the pywr model: switches dams on and off"""
        if self.current_status[dam_name] == DamStatus.ON:
            return
        if dam_name not in self.defaults:
            print(
                f"No data for restoring {dam_name}'s status available.")
            return
        default_max_volume = self.defaults[dam_name]['max_volume']
        default_init_volume = self.defaults[dam_name]['initial_volume']
        default_efficiency = self.defaults[dam_name]['efficiency']
        reservoir_node = self.pywr_model.get_node(name=dam_name)
        if reservoir_node is None:
            print(f"Unable to switch on reservoir {dam_name} Not found.")
            return
        # 1. Find elevation parameter linked to the storage node
        elev_par = self.pywr_model.get_parameter(
            field_name="_node",
            keyword="level",
            field_value=dam_name,
            par_type='InterpolatedVolumeParameter'
        )
        if elev_par is None:
            print(f"Unable to switch on dam {dam_name}. No elev. parameter found.")
            return
        hp_recorder = self.pywr_model.get_hp_recorder(
            elev_par_name=elev_par.name)
        if hp_recorder is None:
            print(f"Unable to switch off dam {dam_name}. No HP recorded found.")
            return
        # Restore defaults (turn dam on)
        reservoir_node.initial_volume = default_init_volume
        reservoir_node.max_volume = default_max_volume
        hp_recorder.efficiency = default_efficiency
        # Update dam status to ON
        self.current_status[dam_name] = DamStatus.ON
        print(f"Switched on dam {dam_name}")

    def switch_off(self, dam_name: str) -> None:
        """Switch the dam off, skip if dam is already off. Update model and
        then update status."""
        if self.current_status[dam_name] == DamStatus.OFF:
            return
        if dam_name not in self.defaults:
            self.defaults[dam_name] = {}

        reservoir_node = self.pywr_model.get_node(name=dam_name)
        if reservoir_node is None:
            print(f"Unable to switch off dam {dam_name} Reservoir not found.")
            return
        # Get reservoir's max and initial volumes
        max_volume = getattr(reservoir_node, "max_volume")
        initial_volume = getattr(reservoir_node, "initial_volume")
        # 1. Find elevation parameter linked to the storage node
        elev_par = self.pywr_model.get_parameter(
            field_name="_node",
            keyword="level",
            field_value=dam_name,
            par_type='InterpolatedVolumeParameter'
        )
        # 2. Find HP recorder and set the efficiency to zero
        # (or alternatively turbine elev to a very large number)
        if elev_par is None:
            print(f"Unable to switch off dam {dam_name}. No elev. parameter found.")
            return
        hp_recorder = self.pywr_model.get_hp_recorder(
            elev_par_name=elev_par.name)
        if hp_recorder is None:
            print(f"Unable to switch off dam {dam_name}. No HP recorded found.")
            return
        efficiency = hp_recorder.efficiency
        # Set defaults
        self.defaults[dam_name]['max_volume'] = max_volume
        self.defaults[dam_name]['initial_volume'] = initial_volume
        self.defaults[dam_name]['efficiency'] = efficiency
        # Turn dam off
        reservoir_node.max_volume = reservoir_node.min_volume
        reservoir_node.initial_volume = reservoir_node.min_volume
        hp_recorder.efficiency = 0.0
        # Update dam status to OFF
        self.current_status[dam_name] = DamStatus.OFF
        print(f"Switched off dam {dam_name}")

    def apply_scenario(self) -> None:
        """Sets the scenario in the pywr model"""
        statuses = self.scenario.portfolio[self.pywr_model.basin]
        for dam_name, dam_status in statuses.items():
            if dam_status in [DamStatus.OFF, DamStatus.UNDEFINED]:
                self.switch_off(dam_name)
            else:
                self.switch_on(dam_name)

    def restore_from_defaults(self) -> None:
        """Restores the changes made to the model from self.defaults"""
        raise NotImplementedError

    def reset_model(self, file_name: Path) -> None:
        """Reset the model to status in the model .json file"""
        self.pywr_model.model.reload(file_name)


@dataclass
class PyWrModelWrapper:
    """ """
    model: pywr.core.Model
    basin: ModelBasin

    @property
    def storage_nodes(self) -> List[pywr.nodes.Storage]:
        """ """
        return [node for node in self.model.nodes if
                isinstance(node, pywr.nodes.Storage)]

    @property
    def storagenode_names(self) -> List[str]:
        """Return a list of names of storage nodes in the model"""
        # model.graph, model.component_graph
        return [node.name for node in self.storage_nodes]

    def get_node(self, name: str) -> Optional[pywr.nodes.Node]:
        """Find node by name"""
        for node in self.model.nodes:
            if node.name == name:
                return node
        return None

    def _infer_dam_type(self, name: str) -> DamType:
        """Suggests dam type from volumes data in the pywr model"""
        dam_node = self.get_node(name)
        EPS_REL: float = 0.1
        EPS_ABS: float = 30
        if dam_node is not None:
            max_volume = getattr(dam_node, 'max_volume')
            min_volume = getattr(dam_node, 'min_volume', 0)
            if (max_volume - min_volume)/max_volume < EPS_REL or \
                    max_volume < EPS_ABS:
                return DamType.ROR
            return DamType.STORAGE
        raise ReservoirNotFound(f"Dam {name} not found")

    def get_parameter(
            self, field_name: str,
            field_value: str,
            keyword: str,
            par_type: Optional[str] = None) -> Optional[pywr.parameters.Parameter]:
        """Finds parameter by type, field name and field value"""
        for parameter in self.model.parameters:
            name = getattr(parameter, 'name', "")
            if name is None:
                continue
            if keyword not in name:
                continue
            if par_type is not None:
                # Check type
                if not type(parameter).__name__ == par_type:
                    continue
            if getattr(parameter, field_name).name == field_value:
                return parameter
        return None

    def get_hp_recorder(
            self, elev_par_name: str) -> Optional[pywr.recorders.Recorder]:
        """ """
        for recorder in self.model.recorders:
            if not type(recorder).__name__ == "HydropowerRecorder":
                continue
            if recorder.water_elevation_parameter.name == elev_par_name:
                return recorder
        return None

    def reload(self, file_name: Path) -> None:
        """
        Reloads the model from file, e.g. for resetting to default values
        """
        self.model = pywr.core.Model.load(file_name.as_posix())


@dataclass
class ScenarioSimulator:
    """Facade for the pywr model and the Scenario classes"""
    _pywr_model: PyWrModelWrapper = field(repr=False)
    _scenario: Scenario = field(repr=False)

    def __post_init__(self) -> None:
        self.scenario_setter = ScenarioSetter(self._pywr_model, self._scenario)

    def apply_scenario(self) -> None:
        self.scenario_setter.apply_scenario()

    def simulate(self) -> Model:
        """Runs the pywr model and returns the simulated model object"""
        self.scenario_setter.pywr_model.model.run()
        return self.scenario_setter.pywr_model.model


if __name__ == "__main__":
    import sys
    # Test scenario selection feature on the Sittang model
    MODEL_PATH = "../../models/pywr/Sittaung/Sittaung_pywr_historical_southampton_new_Kc.json"
    sittaung_model = Model.load(get_package_file(MODEL_PATH).as_posix())
    model1 = PyWrModelWrapper(sittaung_model, basin=ModelBasin.SITTAUNG)
    # Get scenario files
    SC1_FILE = "../../scenarios/all.yaml"
    SC2_FILE = "../../scenarios/existing_and_construction.yaml"
    # Initialize scenario with all dams
    scenario1 = Scenario.from_file(
        name="scenario 1", file_name=get_package_file(SC1_FILE))
    # Initialize scenario with built and under construction dams
    scenario2 = Scenario.from_file(
        name="scenario 2", file_name=get_package_file(SC2_FILE))

    print("Creating scenario 1 - all dams are ON")
    sim1 = ScenarioSimulator(model1, scenario1)
    print("Applying scenario 1...")
    sim1.apply_scenario()
    print("Simulating scenario 1...")
    out1 = sim1.simulate()
    out1.to_dataframe().to_excel(
        get_package_file('../../outputs') / 'sc1_output.xlsx')
    #print("default values for turning dams back on")
    #print(sim1.scenario_setter.defaults)
    #print("current statuses of dams")
    #print(sim1.scenario_setter.current_status)
    print("Creating scenario 2 - existing and under construction dams only")
    model1.reload(get_package_file(MODEL_PATH))
    sim2 = ScenarioSimulator(model1, scenario2)
    print("Applying scenario 2...")
    sim2.apply_scenario()
    print("Simulating scenario 2...")
    out2 = sim2.simulate()
    out2.to_dataframe().to_excel(
        get_package_file('../../outputs') / 'sc2_output.xlsx')

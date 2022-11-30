""" Class structure for Dam Selection """
from __future__ import annotations
import os
from dataclasses import dataclass, field
import pathlib
from typing import Tuple, List, Dict, Optional, ClassVar, Any, Callable
from enum import Enum, auto
import pandas as pd
import geopandas as gpd
import pywr
import pywr.core
from myanmar_hydro.utils import (
    get_package_file, load_json, read_config, save_to_yaml)

# Get a translation between pywr and ifc names: best to do that in a yaml file
# Add basin types to the above list
ON_STATUSES = ['on', 'true', 'yes', 'active']
OFF_STATUSES = ['off', 'false', 'no', 'inactive']


# Custom exceptions
class ReservoirNotFound(Exception):
    """ """


class ParameterNotFound(Exception):
    """ """


class TurbineDataNotFound(Exception):
    """ """


class InconsistentData(Exception):
    """ """


class BasinNotFound(Exception):
    """ """


class DamType(Enum):
    """ """
    ROR = auto()
    STORAGE = auto()


class ModelBasin(Enum):
    """Basins represented in the pywr model(s).
    Sittaung contains four basins: Sittaung, Mekong, Rakhine, Tanintharyi"""
    IRRAWADDY = auto()
    SALWEEN = auto()
    SITTAUNG = auto()


class DamStatus(Enum):
    """ """
    ON = auto()
    OFF = auto()
    UNDEFINED = auto()


@dataclass
class IFCPywrNameMap:
    """Maps reservoir names in the IFC database to reservoir names in the
        PyWr models."""
    _ifc_pywr_map_file: ClassVar[str] = get_package_file(
        "config/ifc_pywr_name_map.csv")
    ifc_to_pywr_map: Dict[str, str] = field(default_factory=dict)
    pywr_to_ifc_map: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        self.ifc_to_pywr_map = pd.read_csv(
            self._ifc_pywr_map_file, header=None,
            index_col=0, skiprows=1).squeeze("columns").to_dict()
        self.pywr_to_ifc_map = {
            pywr_name: ifc_name for ifc_name, pywr_name in
            self.ifc_to_pywr_map.items()}

    def to_pywr(self, ifc_name: str) -> str:
        """ """
        try:
            return self.ifc_to_pywr_map[ifc_name]
        except KeyError as exc:
            raise KeyError(
                f"Reservoir {ifc_name} not in the dictionary") from exc

    def to_ifc(self, pywr_name: str) -> str:
        """ """
        try:
            return self.pywr_to_ifc_map[pywr_name]
        except KeyError as exc:
            raise KeyError(
                f"Reservoir {pywr_name} not in the dictionary") from exc


@dataclass
class IFCDamData:
    """ """
    name: str
    data: dict

    @classmethod
    def from_dams_db(cls, name: str, dams: AllDamsDataSources) -> IFCDamData:
        """ """
        return dams.get_ifc_data(name_ifc=name)

    @property
    def status(self, long: bool = False) -> str:
        """
        Returns short status (E, P, I, C) or a long status (e.g. Built,
        Identified, MOA, etc.)

        Legend:
        --------------------------------------
            E = Existing
            P = Planned
            I = Identified
            C = (Under) construction
        --------------------------------------
        """
        _STATUS_FIELD = "Status"
        _STATUS_FIELD2 = "Status 2"
        if not long:
            return self.data[_STATUS_FIELD2]
        return self.data[_STATUS_FIELD]

    @property
    def basin(self) -> ModelBasin:
        """Get the basin for the purposes of identifying the pywr model in
        which the dam is situated"""
        BASIN_FIELD = "Basin"
        _ifc_basin_map: Dict[str, ModelBasin] = {
            "Ayeyarwady": ModelBasin.IRRAWADDY,
            "Sittaung": ModelBasin.SITTAUNG,
            "Mekong": ModelBasin.SITTAUNG,
            "Tanintharyi": ModelBasin.SITTAUNG,
            "Rakhine": ModelBasin.SITTAUNG,
            "Thanlwin": ModelBasin.SALWEEN}
        return _ifc_basin_map[self.data[BASIN_FIELD]]

    @property
    def coordinates(self) -> Tuple[float, float]:
        """Get dam coordinates (LAT, LON)"""
        return self.data['LAT N'], self.data['LON E']

    @property
    def dam_type(self) -> DamType:
        """ """
        DAM_TYPE_FIELD = "Ror or Sto"
        _ifc_dam_type_map: Dict[str, DamType] = {
            "S": DamType.STORAGE, "RoR": DamType.ROR}
        return _ifc_dam_type_map[self.data[DAM_TYPE_FIELD]]


@dataclass
class PywrDamData:
    """ """
    name: str  # name in pywr nomenclature
    reservoir: dict
    turbine: dict

    # TODO: Create a constructor class method getting data from AllDamsDataSources

    @property
    def dam_type(self) -> DamType:
        """Infers the type of the reservoir from the difference between
        its minimum and maximum volume.

        Can be used if data classifying dams by name is absent.
        """
        _EPS_REL = 0.05  # min relative difference between max and min volume
                         # that classifies the reservoir as storage
        _EPS_ABS = 30    # min. volume below which the reservoir is RoR

        min_volume: float = self.reservoir.get('min_volume', 0)
        max_volume: float = self.reservoir['max_volume']
        vol_difference = abs(max_volume - min_volume)
        is_dam_ror = [
            max_volume == 0,
            vol_difference / max_volume < _EPS_REL,
            max_volume < _EPS_ABS
        ]
        if any(is_dam_ror):
            return DamType.ROR
        return DamType.STORAGE

    @property
    def max_volume(self) -> float:
        """ """
        return self.reservoir['max_volume']

    @property
    def min_volume(self) -> float:
        """ """
        return self.reservoir.get('min_volume', 0.0)

    @property
    def turbine_elevation(self) -> float:
        """ """
        return self.turbine['turbine_elevation']


@dataclass
class Dam:
    """
    Collector of dam data from two different data sources:
        1. The Pywr model data
        2. The IFC (geospatial) database of hydroelectric dams
    """
    _id: int = field(init=False)
    pywr_data: PywrDamData
    ifc_data: IFCDamData
    _EXISTING_DAM_STATUSES: ClassVar[List[str]] = ["E", "C"]

    def __post_init__(self) -> None:
        self._id = self.ifc_data.data['ID']

    @property
    def pywr_name(self) -> str:
        """ """
        return self.pywr_data.name

    @property
    def ifc_name(self) -> str:
        """ """
        return self.ifc_data.name

    def is_existing(self) -> bool:
        """Returns dam status existing/non-existing"""
        if self.ifc_data.status in self._EXISTING_DAM_STATUSES:
            return True
        return False


class AllDamsDataSources:
    """Stores IFC (geospatial) and PyWr (water resources) data about dams
    in a single place.
    """
    config_file: pathlib.Path = get_package_file("config/main_config.yaml")
    config: dict = read_config(config_file)

    # Retrieve ifc data paths from config
    ifc_data_file: str = config['local_data']['ifc']
    # Retrieve pywr model data paths from config
    _pywr_model_folder: str = config['local_data']['pywr']['model_folder']
    master_irrawaddy_model: str = \
        config['local_data']['pywr']['Irrawaddy']['hist_newKc']
    master_salween_model: str = \
        config['local_data']['pywr']['Salween']['hist_newKc']
    master_sittaung_model: str = \
        config['local_data']['pywr']['Sittaung']['hist_newKc']

    def __init__(self) -> None:
        """ """
        self.ifc_data: gpd.geodataframe.GeoDataFrame = \
            gpd.read_file(get_package_file(self.ifc_data_file))
        self.ifc_data.set_index('DAM_NAME', inplace=True)

        self.pywr_data: Dict[ModelBasin, dict] = {}
        basins: List[ModelBasin] = [
            ModelBasin.IRRAWADDY, ModelBasin.SALWEEN, ModelBasin.SITTAUNG]
        model_files: List[str] = [
            os.path.join(self._pywr_model_folder, self.master_irrawaddy_model),
            os.path.join(self._pywr_model_folder, self.master_salween_model),
            os.path.join(self._pywr_model_folder, self.master_sittaung_model)
        ]
        for basin, model_file in zip(basins, model_files):
            self.pywr_data[basin] = load_json(get_package_file(model_file))

    def available_reservoirs(self, basin: ModelBasin) -> List[str]:
        """Return list of reservoirs for a given model basin"""
        reservoir_list: List[str] = []
        basin_data = self.pywr_data[basin]
        for node in basin_data['nodes']:
            if node['type'] in ['storage', 'reservoir']:
                reservoir_list.append(node['name'])
        return reservoir_list

    @staticmethod
    def _get_ifc_data(
            name_ifc: str, ifc_db: gpd.geodataframe.GeoDataFrame) -> IFCDamData:
        """ """
        return IFCDamData(name=name_ifc, data=ifc_db.loc[name_ifc].to_dict())

    def get_ifc_data(self, name_ifc: str) -> IFCDamData:
        """ """
        return self._get_ifc_data(name_ifc, self.ifc_data)

    @staticmethod
    def _get_pywr_data(
            name_pywr: str, model_data: Dict[ModelBasin, dict],
            basin: ModelBasin) -> PywrDamData:
        """ """
        reservoir_data: dict = {}
        turbine_data: dict = {}
        data = model_data[basin]
        # 1. Find the reservoir
        for node in data['nodes']:
            if node['name'] == name_pywr:
                reservoir_data = node
                reservoir_data.pop("name")
                break
        if not reservoir_data:
            raise ReservoirNotFound(f"Reservoir {name_pywr} not found")
        # 2. Find the water_elevation_parameter for the reservoir
        for parameter_name, parameter_data in data['parameters'].items():
            if parameter_data['type'] == "interpolatedvolume" and \
                    parameter_data['node'] == name_pywr:
                interp_vol_parameter = parameter_name
                break
        if not interp_vol_parameter:
            raise ParameterNotFound(
                f"Interp. volume parameter for reservoir {name_pywr} not found")
        # Find the turbine information from the recorder using the
        # found interpolatedvolume parameter for information about water head
        for recorder_name, recorder_data in data['recorders'].items():
            try:
                water_elev_par = recorder_data["water_elevation_parameter"]
            except KeyError:
                pass
            else:
                if water_elev_par == interp_vol_parameter:
                    turbine_data = recorder_data
                    turbine_data.pop('type', None)
                    turbine_data['recorder_name'] = recorder_name
                    break
        if not turbine_data:
            raise TurbineDataNotFound(
                f"Turbine data for reservoir {name_pywr} not found")
        return PywrDamData(
            name=name_pywr, reservoir=reservoir_data, turbine=turbine_data)

    def get_dam_by_ifc_name(
            self, name: str, basin: Optional[ModelBasin] = None) -> Dam:
        """ """
        ifc_data = self._get_ifc_data(name_ifc=name, ifc_db=self.ifc_data)
        name_pywr = IFCPywrNameMap().to_pywr(name)

        if basin is not None:
            pywr_data = self._get_pywr_data(name_pywr, self.pywr_data, basin)
        else:
            for _basin in ModelBasin:
                try:
                    pywr_data = self._get_pywr_data(
                        name_pywr, self.pywr_data, basin=_basin)
                except ReservoirNotFound:
                    pass
                else:
                    break
            else:
                raise ReservoirNotFound(f"Reservoir {name_pywr} not found.")
        return Dam(pywr_data, ifc_data)

    def get_dam_by_pywr_name(
            self, name: str, basin: Optional[ModelBasin] = None) -> Dam:
        """Retrieve dam object form data based on the pywr reservoir name"""
        name_ifc = IFCPywrNameMap().to_ifc(name)
        return self.get_dam_by_ifc_name(name=name_ifc, basin=basin)


@dataclass
class Scenario:
    """Define the status of the dam for each dam in available dams"""
    name: str
    # Dictionary between pywr_name and DamStatus
    portfolio: Dict[ModelBasin, Dict[str, DamStatus]]

    _basin_map: ClassVar[Dict[str, ModelBasin]] = {
        "Irrawaddy": ModelBasin.IRRAWADDY,
        "Salween": ModelBasin.SALWEEN,
        "Sittaung": ModelBasin.SITTAUNG
    }

    @classmethod
    def from_file(cls, name: str, file_name: pathlib.Path) -> Scenario:
        """Load dam scenario from yaml file."""
        portfolio: Dict[ModelBasin, Dict[str, DamStatus]] = {
            ModelBasin.IRRAWADDY: {},
            ModelBasin.SALWEEN: {},
            ModelBasin.SITTAUNG: {}
        }
        scenario_data: Dict[str, str] = read_config(file_name)
        for basin_str, _data in scenario_data.items():
            model_basin = cls._basin_map[basin_str]
            for pywr_dam_name, _status in _data.items():
                if _status.lower() in ON_STATUSES:
                    dam_status = DamStatus.ON
                elif _status.lower() in OFF_STATUSES:
                    dam_status = DamStatus.OFF
                else:
                    dam_status = DamStatus.UNDEFINED
                portfolio[model_basin][pywr_dam_name] = dam_status
        return cls(name, portfolio)

    def _get_basin(self, dam_name: str) -> ModelBasin:
        for basin, dam_status in self.portfolio.items():
            if dam_name in dam_status.keys():
                return basin
        raise BasinNotFound(f"Basin for dam {dam_name} not found.")

    def turn_off(self, dam_name: str, basin: Optional[ModelBasin] = None,
                 callback: Optional[Callable] = None):
        """ """
        if basin is None:
            basin = self._get_basin(dam_name)
        statuses = self.portfolio[basin]
        if statuses[dam_name] in [DamStatus.ON, DamStatus.UNDEFINED]:
            statuses[dam_name] = DamStatus.OFF
            # Call a callback if provided

    def turn_on(self, dam_name: str, basin: Optional[ModelBasin] = None,
                callback: Optional[Callable] = None):
        """ """
        if basin is None:
            basin = self._get_basin(dam_name)
        statuses = self.portfolio[basin]
        if statuses[dam_name] in [DamStatus.OFF, DamStatus.UNDEFINED]:
            statuses[dam_name] = DamStatus.ON
            # Call a callback if provided


@dataclass
class DamCollection:
    """Collection of all available dams."""
    dams: Dict[str, Dam]  # Dictionary between pywr_names and Dam objects

    @classmethod
    def from_pywr_names(
            cls, names: List[str],
            source_data: AllDamsDataSources) -> DamCollection:
        """ """
        dams = {name: source_data.get_dam_by_pywr_name(name) for name in names}
        return cls(dams)


class ScenarioFileCreator:
    """ """
    SCENARIO_FOLDER: pathlib.Path = get_package_file('../../scenarios')

    def __init__(self) -> None:
        """ """
        self.dict_of_all_dams: Dict[str, List[str]] = \
            read_config(get_package_file('config/hp_dam_list.yaml'))
        self.dam_data: Dict[str, Any] = \
            read_config(get_package_file('config/dam_config.toml'))
        if not self. _is_data_consistent():
            raise InconsistentData(
                "Lists of dam names across data sources do not match")

    def _is_data_consistent(self) -> bool:
        """Check if both data sources contain the same dams"""
        return bool(self._hp_dams_from_list() == self._hp_dams_from_config())

    def _hp_dams_from_list(self) -> Dict[str, List[str]]:
        """ """
        for _, dam_list in self.dict_of_all_dams.items():
            dam_list.sort()
        return self.dict_of_all_dams

    def _hp_dams_from_config(self) -> Dict[str, List[str]]:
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

    def create_preset_scenarios(self) -> None:
        """ """
        _scenarios: Dict[str, Dict[str, List[str]]] = {
            'all': {
                'types': ["S", "RoR"],
                'statuses': ["E", "C", "P", "I"]
            },
            'existing_and_construction': {
                'types': ["S", "RoR"],
                'statuses': ["E", "C"]
            },
            'existing_construction_and_planned_ror': {
                'types': ["RoR"],
                'statuses': ["E", "C", "P"]
            },
            'existing_construction_and_planned': {
                'types': ["S", "RoR"],
                'statuses': ["E", "C", "P"]
            },
            'existing_construction_planned_ident_ror': {
                'types': ["RoR"],
                'statuses': ["E", "C", "P", "I"]
            },
        }
        for scenario_name, scenario_config in _scenarios.items():
            scenario_file = '.'.join([scenario_name, 'yaml'])
            self.create_preset_scenario(
                file_name=scenario_file,
                types=scenario_config['types'],
                statuses=scenario_config['statuses'])

    def create_preset_scenario(
            self, file_name: str, types: Optional[List[str]] = None,
            statuses: Optional[List[str]] = None) -> None:
        """Creates a yaml file describing a dam porfolio, i.e. dams that are
        operational in the water resources models.

        Args:
            - file_name: name of the yaml output file with dam scenario
            - types: (Optional) types of dams (S/RoR) included in the scenario
            - statuses: (Optional) short status names of (new) dams included in
                the scenario
        """
        out_dict: Dict[str, Dict[str, str]] = {}
        for basin, list_of_dams in self.dict_of_all_dams.items():
            dam_statuses: Dict[str, str] = {}
            for dam_name in list_of_dams:
                # Existing and under construction dams added automatically
                if self.dam_data[dam_name]['status2'] in ['E', 'C']:
                    dam_statuses[dam_name] = 'on'
                    continue
                if statuses is not None:
                    if self.dam_data[dam_name]['status2'] not in statuses:
                        dam_statuses[dam_name] = 'off'
                        continue
                else:
                    pass
                if types is not None:
                    if self.dam_data[dam_name]['type'].lower() not in \
                            [type.lower() for type in types]:
                        dam_statuses[dam_name] = 'off'
                        continue
                else:
                    pass
                dam_statuses[dam_name] = 'on'
            out_dict[basin] = dam_statuses
        save_to_yaml(data=out_dict, file_path=self.SCENARIO_FOLDER / file_name)


if __name__ == '__main__':
    import sys
    sc1 = Scenario.from_file(
        scenario_name="SC1",
        file_name=get_package_file('../../scenarios/existing_construction_and_planned_ror.yaml'))
    print(sc1)
    sys.exit()
    """ """
    sc_creator = ScenarioFileCreator()
    sc_creator.create_preset_scenarios()
    dam_data = AllDamsDataSources()
    name_mapper = IFCPywrNameMap()
    print(name_mapper.ifc_to_pywr_map)
    name1_pywr = 'Hawkham (Upper)'
    name1_ifc = 'Hawkham (upper)'

    dam = dam_data.get_dam_by_pywr_name(name=name1_pywr)
    print(dam.pywr_data.turbine)

""" """
from __future__ import annotations
from typing import Dict, Tuple, Final, List, Optional
import pathlib
from random import randint
from dataclasses import dataclass, field
from myanmar_hydro.dam_model.template import GenericDam, ONOFFStatus, \
    TypeByVolume
from myanmar_hydro.utils import load_json, get_package_file
from myanmar_hydro.app_logger import create_logger
from myanmar_hydro.scenarios.inv_scenario import InvestmentScenario

# Create a logger
logger = create_logger(logger_name=__name__)

ON_STATUSES = ['on', 'true', 'yes', 'active']
OFF_STATUSES = ['off', 'false', 'no', 'inactive']


# Custom exceptions
class ReservoirNotFound(Exception):
    """Custom exception raised if reservoir not found in data"""


class ParameterNotFound(Exception):
    """Custom exception raised if pywr parameter not found in data"""


class TurbineDataNotFound(Exception):
    """Custom exception raised if turbine not found in data"""


@dataclass
class PywrDamParameters:
    """Container for pywr dam data"""
    reservoir: Dict = field(default_factory=dict)
    turbine: Dict = field(default_factory=dict)


# Custom typing aliases
Coordinate = Tuple[float, float]
DamName = str
DamTextStatus = str


@dataclass
class PywrDB:
    """Container for a Pywr model dictionary containing a number of dams"""
    data: Dict  # Store pywr model in dictionary format

    @classmethod
    def from_file(cls, file: pathlib.Path) -> PywrDB:
        """Instantiate PywrDB object from Pywr JSON file"""
        return cls(data=load_json(file))

    @property
    def reservoir_names(self) -> List[str]:
        """List all names of storage nodes in the pywr model.
        Note, that not all storage nodes are necessarily dams. They can as well
        be potable reservoirs or natural lakes."""
        reservoir_list: List[str] = []
        for node in self.data['nodes']:
            if node['type'] in ['storage', 'reservoir']:
                reservoir_list.append(node['name'])
        return reservoir_list

    def get_dam(self, pywr_dam_name: str) -> PywrDam:
        """Find dam in source data by (pywr) reservoir name and retrieve dam
        data"""
        dam_data = PywrDamParameters()
        # 1. Find the reservoir
        for node in self.data['nodes']:
            if node['name'] == pywr_dam_name:
                reservoir_data = node.copy()
                reservoir_data.pop("name")
                break
        if not reservoir_data:
            raise ReservoirNotFound(f"Reservoir {pywr_dam_name} not found")
        # 2. Find the water_elevation_parameter for the reservoir
        for parameter_name, parameter_data in self.data['parameters'].items():
            if parameter_data['type'] == "interpolatedvolume" and \
                    parameter_data['node'] == pywr_dam_name:
                interp_vol_parameter = parameter_name
                break
        if not interp_vol_parameter:
            raise ParameterNotFound(
                f"Interp. volume parameter for reservoir {pywr_dam_name} not found")
        # Find the turbine information from the recorder using the
        # found interpolatedvolume parameter for information about water head
        for recorder_name, recorder_data in self.data['recorders'].items():
            try:
                water_elev_par = recorder_data["water_elevation_parameter"]
            except KeyError:
                pass
            else:
                if water_elev_par == interp_vol_parameter:
                    turbine_data = recorder_data.copy()
                    turbine_data.pop('type', None)
                    turbine_data['recorder_name'] = recorder_name
                    break
        if not turbine_data:
            raise TurbineDataNotFound(
                f"Turbine data for reservoir {pywr_dam_name} not found")
        # Create a PywrDam object. Currently, uid is generated at random and
        # status is initialised as unknown because there is no information stored
        # in the pywr model about the construction statuses of assets
        dam_data.reservoir = reservoir_data
        dam_data.turbine = turbine_data
        return PywrDam(
            uid=str(randint(1, 1_000)), name=pywr_dam_name, data=dam_data,
            status=ONOFFStatus.UNKNOWN)


class PywrDam(GenericDam):
    """Container for Dam information stored in the Pywr model file"""
    def __init__(
            self, uid: str, name: str, data: PywrDamParameters,
            status: ONOFFStatus = ONOFFStatus.UNKNOWN) -> None:
        super().__init__(uid, name, status)
        self.data = data
        
    def __str__(self) -> str:
        return f"Pywr dam with name {self._name}"
        
    @staticmethod
    def from_pywr_db(name: str, dam_db: PywrDB) -> PywrDam:
        """ """
        return dam_db.get_dam(pywr_dam_name=name)

    @property
    def coordinates(self) -> Coordinate:
        """Get dam coordinates (LAT, LON)"""
        position = self.data.reservoir.get('position', None)
        if not position:
            return (0.0, 0.0)
        return position['geographic'][1], position['geographic'][0]

    @property
    def max_volume(self) -> float:
        """Return reservoir maximum volume"""
        return self.data.reservoir['max_volume']
    
    @property
    def initial_volume(self) -> float:
        """Return reservoir initial volume"""
        return self.data.reservoir["initial_volume"]

    @property
    def min_volume(self) -> float:
        """Return reservoir minimum volume"""
        return self.data.reservoir.get('min_volume', 0.0)

    @property
    def turbine_elevation(self) -> float:
        """Reservoir reservoir turbine elevation"""
        return self.data.turbine['turbine_elevation']
    
    @property
    def turbine_efficiency(self) -> float:
        """Turbine efficiency"""
        return self.data.turbine["efficiency"]

    @property
    def dam_type(self) -> TypeByVolume:
        """Infers the type of the reservoir from the difference between
        its minimum and maximum volume.

        Can be used if data classifying dams by name is absent.
        """
        # min relative difference between max and min volume that classifies 
        # the reservoir as storage
        _eps_rel: Final[float] = 0.05
        # min. volume below which the reservoir is RoR
        _eps_abs: Final[float] = 30.0
        min_volume: float = self.data.reservoir.get('min_volume', 0)
        max_volume: float = self.data.reservoir['max_volume']
        vol_difference = abs(max_volume - min_volume)
        is_dam_ror = [
            max_volume == 0,
            vol_difference / max_volume < _eps_rel,
            max_volume < _eps_abs]
        if any(is_dam_ror):
            return TypeByVolume.ROR
        return TypeByVolume.STORAGE


# TODO: Make this class an abstract class and remove IfcDamCollection
class PywrDamCollection:
    """Collection of Pywr dams"""
    def __init__(self, pywr_dams: List[PywrDam]) -> None:
        self.dams = pywr_dams
        self._current: int = -1
        
    def find_by_name(self, dam_name: str) -> Optional[PywrDam]:
        """Find a dam from a list of dams by dam name"""
        for dam in self.dams:
            if dam.name == dam_name:
                return dam
        logger.warning("Dam %s could not be found in data", dam_name)
        return None
    
    def set_statuses(self, statuses: Dict[DamName, ONOFFStatus]) -> None:
        """Batch set statuses based on the argument config hash map"""
        for dam in self.dams:
            current_dam_name = dam.name
            if current_dam_name not in statuses:
                logger.warning(
                    "Status config of dam %s was not found", current_dam_name)
                continue
            if statuses[current_dam_name] == ONOFFStatus.ON:
                dam.switch_on()
            elif statuses[current_dam_name] == ONOFFStatus.OFF:
                dam.switch_off()
            else:
                logger.warning(
                    "Config dam status %s not recognized", 
                    statuses[current_dam_name])
                
    def apply_scenario(self, scenario: InvestmentScenario) -> None:
        """Set dam statuses in the collection to match investmen scenario"""
        self.set_statuses(statuses=scenario.config)

    def switch_all_on(self) -> None:
        """Switch on all dams in collection"""
        for dam in self.dams:
            dam.switch_on()

    def switch_all_off(self) -> None:
        """Switch off all dams in collection"""
        for dam in self.dams:
            dam.switch_off()
        
    def __iter__(self):
        return self

    def __next__(self):
        self._current += 1
        if self._current < len(self.dams):
            return self.dams[self._current]
        self._current = -1
        raise StopIteration
    
    @classmethod
    def from_db(
            cls, pywr_names: List[str], dam_db: PywrDB) -> PywrDamCollection:
        """Create Pywr dam collection from a list of dam names and Ifc dam
        database"""
        pywr_dams = [PywrDam.from_pywr_db(name, dam_db) for name in pywr_names]
        return cls(pywr_dams)


def test() -> None:
    """Run a quick test of pywr dam model functionality"""
    pywr_db = PywrDB.from_file(
        file=pathlib.Path(
            get_package_file(
                "../../models/pywr/Irrawaddy/Irrawaddy_pywr_historical_hms.json")))
    print("Reservoir names")
    print(pywr_db.reservoir_names)
    print("Finding Shweli3 dam")
    dam1 = pywr_db.get_dam("Shweli3")
    print(dam1)
    print(dam1.dam_type)
    print("Dam coordinates, LAT/LON")
    print(dam1.coordinates)
    dam_collection = PywrDamCollection.from_names(
        pywr_names = ['Mone Chaung', 'Myitsone', 'Myittha', 'Myogyi', 'Nam Hsim'],
        dam_db=pywr_db)
    for dam in dam_collection:
        print(dam)


if __name__ == "__main__":
    """ """
    test()
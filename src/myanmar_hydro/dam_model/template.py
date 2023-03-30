""" """
from typing import Literal
from enum import Enum, auto
from abc import ABC, abstractmethod


class ONOFFStatus(Enum):
    """Defines whether the dam is active or inactive, e.g. in a simulation"""
    ON = auto()
    OFF = auto()
    UNKNOWN = auto()


class TypeByVolume(Enum):
    """Classification of dams into Run off River and Storage (with retention)"""
    ROR = auto()
    STORAGE = auto()
    UNKNOWN = auto()
    
    
class ModelBasin(Enum):
    """Basins represented in the pywr model(s).
    Sittaung contains four basins: Sittaung, Mekong, Rakhine, Tanintharyi"""
    IRRAWADDY = auto()
    SALWEEN = auto()
    SITTAUNG = auto()


DefinitiveDamStatus = Literal[ONOFFStatus.ON, ONOFFStatus.OFF]


class GenericDam(ABC):
    """Template for a generic dam type

    Attributes:
        _uid (str: private) - unique identifier
        _name (str: private) - dam name
        _onoffstatus (enum: private) - dam ON/OFF/UNKNOWN status
    """
    def __init__(
            self, uid: str, name: str, 
            status: ONOFFStatus = ONOFFStatus.UNKNOWN) -> None:
        """ """
        self._uid = uid
        self._name = name
        self._onoffstatus = status

    @property
    def uid(self) -> str:
        """Returns a unique ID"""
        return self._uid

    @uid.setter
    def uid(self, uid: str) -> None:
        """Set dam's unique ID"""
        self._uid = uid

    @property
    def name(self) -> str:
        """Returns dam name"""
        return self._name

    @name.setter
    def name(self, name: str) -> None:
        """Set dam name"""
        self._name = name

    @property
    def onoff_status(self) -> ONOFFStatus:
        """Returns dam's on/off status. This does not have to correspond to
        dam status according to data as it's an input parameter that changes
        depending on e.g. development scenario used in simulation.
        """
        return self._onoffstatus

    @onoff_status.setter
    def onoff_status(self, status: ONOFFStatus) -> None:
        """Set dam's on/off status"""
        self._onoffstatus = status
        
    def switch_on(self) -> None:
        """Turns dam status to ON"""
        self._onoffstatus = ONOFFStatus.ON
        
    def switch_off(self) -> None:
        """Turns dam status to OFF"""
        self._onoffstatus = ONOFFStatus.OFF

    def is_on(
            self, assume: DefinitiveDamStatus = ONOFFStatus.OFF) -> bool:
        """Returns dam status existing/non-existing/unknown
        If assume is OFF, any status that is not ON or OFF will be assumed OFF
        """
        if assume == ONOFFStatus.OFF:
            on_statuses = [ONOFFStatus.ON]
        else:
            on_statuses = [ONOFFStatus.ON, ONOFFStatus.UNKNOWN]
        return self.onoff_status in on_statuses

    @property
    @abstractmethod        
    def dam_type(self) -> TypeByVolume:
        """Checks if the dam is run off river or storage or unknown type"""


if __name__ == "__main__":
    pass
"""Collection of classes modelling components specific to the Myanmar case 
study"""
from __future__ import annotations
from typing import Dict, Union
from enum import Enum, auto
import pathlib
from dataclasses import dataclass
from myanmar_hydro.dam_model.ifc_dams import IfcDamCollection
from myanmar_hydro.dam_model.pywr_dams import PywrDamCollection


class ModelBasin(Enum):
    """Basins represented in the pywr model(s).
    Sittaung contains four basins: Sittaung, Mekong, Rakhine, Tanintharyi"""
    IRRAWADDY = auto()
    SALWEEN = auto()
    SITTAUNG = auto()


@dataclass
class MyaIfcPywrDamCollection:
    """Database of hydroelectric dams for the Myannmar network"""
    ifc_collection: IfcDamCollection
    irrawaddy_pywr_collection: PywrDamCollection
    salween_pywr_collection: PywrDamCollection
    sittaung_pywr_collection: PywrDamCollection
    
    @classmethod
    def from_config(cls, config_file: pathlib.Path) -> MyaIFCPywrDamCollection:
        """ """
        # TODO: To be implemented
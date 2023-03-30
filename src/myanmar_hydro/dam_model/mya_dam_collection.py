"""Collection of classes modelling components specific to the Myanmar case 
study"""
from __future__ import annotations
import pathlib
from dataclasses import dataclass
from myanmar_hydro.dam_model.ifc_dams import IfcDamCollection
from myanmar_hydro.dam_model.pywr_dams import PywrDamCollection
from myanmar_hydro.dam_model.template import ModelBasin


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
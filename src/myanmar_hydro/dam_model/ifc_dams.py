""" """
from __future__ import annotations
from typing import Dict, Tuple, List, Any
import pathlib
from dataclasses import dataclass
import geopandas as gpd
from myanmar_hydro.dam_model.template import GenericDam, ONOFFStatus, \
    TypeByVolume
from myanmar_hydro.dam_model.mya_dam_collection import ModelBasin
from myanmar_hydro.utils import get_package_file


# Custom type aliases
Coordinate = Tuple[float, float]


class IfcDamNotFound(Exception):
    """Exception raised if IFC dam not found in data"""


class IfcDamDuplicatesFound(Exception):
    """Exception raised if IFC dam is not unique"""


@dataclass
class IfcDB:
    """Container for a GIS GeoDataFrame representing a collection of dams"""
    data: gpd.geodataframe.GeoDataFrame

    @classmethod
    def from_file(cls, file: pathlib.Path) -> IfcDB:
        """Instantiate IfcDB object from geospatial data file, e.g. .shp file"""
        return cls(data=gpd.read_file(file))
    
    @property
    def field_names(self) -> List[str]:
        """List all field (column) names in data"""
        return self.data.columns.values.tolist()
    
    def values_by_field(self, field_name: str) -> List[str]:
        """List all values stored in a given field"""
        return list(self.data[field_name])
    
    def get_dam(self, field_name: str, field_value: Any) -> IfcDam:
        """Find dam by geodatabase field name and field value"""
        try:
            dam_data: List[Dict[str, Any]] = self.data.loc[
                (self.data[field_name] == field_value)].to_dict('records')
        except KeyError as exc:
            raise IfcDamNotFound(
                "Dam was not found in the database.") from exc
        # Return the IFC dam
        if len(dam_data) > 1:
            # Found duplicates
            raise IfcDamDuplicatesFound(
                f"Duplicate dams with field name {field_name} " +
                f"and field value {field_value} found.")
        # Get dam data from a list
        dam_data = dam_data[0]
        dam_id = dam_data["ID"]
        dam_name = dam_data['DAM_NAME']
        ifc_dam = IfcDam(uid=dam_id, name=dam_name, data=dam_data)
        # Set dam status to default
        ifc_dam.onoff_status = ifc_dam.default_status
        return ifc_dam


class IfcDam(GenericDam):
    """Container for Dam information stored in the IFC database"""
    def __init__(
            self, uid: str, name: str, data: Dict,
            status: ONOFFStatus = ONOFFStatus.UNKNOWN) -> None:
        super().__init__(uid, name, status)
        self.data = data
        
    def __str__(self) -> str:
        return f"IFC dam with name {self._name}"

    @staticmethod
    def from_ifc_db(name: str, dams_db: IfcDB) -> IfcDam:
        """Instantiate IfcDam from Ifc dam collection using dam name"""
        return dams_db.get_dam(field_name='DAM_NAME', field_value=name)

    @property
    def coordinates(self) -> Coordinate:
        """Get dam coordinates (LAT, LON)"""
        return self.data['LAT N'], self.data['LON E']

    def ifc_status(self, long: bool = False) -> str:
        """
        Returns short status (E, P, I, C) or a long status (e.g. Built,
        Identified, MOA, etc.) from source (IFC) database

        Legend:
        --------------------------------------
            E = Existing
            P = Planned
            I = Identified
            C = (Under) construction
        --------------------------------------
        """
        if not long:
            return self.data["Status"]
        return self.data["Status 2"]

    @property
    def default_status(self) -> ONOFFStatus:
        """Return dam (default) status from data"""
        if self.ifc_status(long=False) == "E":
            return ONOFFStatus.ON
        return ONOFFStatus.OFF

    @property
    def basin(self) -> ModelBasin:
        """Find out in which river basin basin the dam is situated in.

        Required, e.g. for the purposes of identifying the river basin model in
        which the dam is located
        """
        _ifc_basin_map: Dict[str, ModelBasin] = {
            "Ayeyarwady": ModelBasin.IRRAWADDY,
            "Sittaung": ModelBasin.SITTAUNG,
            "Mekong": ModelBasin.SITTAUNG,
            "Tanintharyi": ModelBasin.SITTAUNG,
            "Rakhine": ModelBasin.SITTAUNG,
            "Thanlwin": ModelBasin.SALWEEN}
        return _ifc_basin_map[self.data["Basin"]]

    @property
    def dam_type(self) -> TypeByVolume:
        """Checks if dam is run off river or storage or unknown type"""
        _ifc_dam_type_map: Dict[str, TypeByVolume] = {
            "S": TypeByVolume.STORAGE,
            "RoR": TypeByVolume.ROR}
        dam_type: str = self.data["Ror or Sto"]
        try:
            return _ifc_dam_type_map[dam_type]
        except KeyError:
            return TypeByVolume.UNKNOWN


class IfcDamCollection:
    """Collection of Ifc dams"""
    def __init__(self, ifc_dams: List[IfcDam]) -> None:
        self.dams = ifc_dams
        self._current: int = -1
 
    def __iter__(self):
        return self

    def __next__(self):
        self._current += 1
        if self._current < len(self.dams):
            return self.dams[self._current]
        self._current = -1
        raise StopIteration
    
    @classmethod
    def from_names(
            cls, ifc_names: List[str], dam_db: IfcDB) -> IfcDamCollection:
        """Create Ifc dam collection from a list of dam names and Ifc dam
        database"""
        ifc_dams = [IfcDam.from_ifc_db(name, dam_db) for name in ifc_names]
        return cls(ifc_dams)


def test() -> None:
    """Quick tast of basic functionalities of IfcDam"""
    ifc_db = IfcDB.from_file(
        file=pathlib.Path(get_package_file("../../bin_data/ifc_database")))
    print("Field names")
    print(ifc_db.field_names)
    print("Dam names")
    print(ifc_db.values_by_field(field_name="DAM_NAME"))
    print("Found dam")
    found_dam = ifc_db.get_dam(field_name="DAM_NAME", field_value='Hkankawn')
    print(found_dam)
    print("IFC short status")
    print(found_dam.ifc_status())
    print(found_dam.onoff_status)
    print(found_dam.data)
    dam_collection = IfcDamCollection.from_names(
        ifc_names=['Kabaung', 'Tha Gyet Chaung'], dam_db=ifc_db)
    print("Printing dams in collection")
    for dam in dam_collection:
        print(dam)


if __name__ == "__main__":
    test()
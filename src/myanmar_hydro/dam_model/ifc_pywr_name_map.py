"""Enable bi-directional translation between pywr dam names and ifc dams
names"""
from typing import Dict, ClassVar
from dataclasses import dataclass, field
import pandas as pd
from myanmar_hydro.utils import get_package_file


IFC_PYWR_NAME_MAP = "config/ifc_pywr_name_map.csv"


@dataclass
class IFCPywrNameMap:
    """Map of reservoir names in the IFC DB to reservoir names in the Pywr model

    Implements mapping specified in a text file in .csv format.

    Attributes:
        _ifc_pywr_map_file (class var, str): Name of the file with the mapping
            between dam names in both models.
        ifc_to_pywr (dict(str, str)): Map between dam names in ifc database
            and dam names in the pywr model.
        pywr_to_ifc (dict(str, str)): Map between dam names in the pywr model
            and dam names in the ifc database.

    """
    _ifc_pywr_map_file: ClassVar[str] = get_package_file(IFC_PYWR_NAME_MAP)
    ifc_to_pywr: Dict[str, str] = field(default_factory=dict)
    pywr_to_ifc: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Initialize attributes from the CSV file."""
        self.ifc_to_pywr = pd.read_csv(
            self._ifc_pywr_map_file, header=None,
            index_col=0, skiprows=1).squeeze("columns").to_dict()
        self.pywr_to_ifc = {
            pywr_name: ifc_name for ifc_name, pywr_name in
            self.ifc_to_pywr.items()}

    def to_pywr(self, ifc_name: str) -> str:
        """Converts dam name in IFC DB to dam name in Pywr model.

        Args:
            ifc_name (str): Dam name in the IFC database

        Returns:
            Dam name in the pywr model.

        Raises:
            KeyError: If ifc_name not found in the name map.

        """
        try:
            return self.ifc_to_pywr[ifc_name]
        except KeyError as exc:
            raise KeyError(
                f"Reservoir {ifc_name} not in the name map") from exc

    def to_ifc(self, pywr_name: str) -> str:
        """Converts dam name in Pywr model to dam name in IFC DB

        Args:
            pywr_name (str): Dam name in the Pywr model

        Returns:
            Dam name in the IFC database.

        Raises:
            KeyError: If pywr_name not found in the name map.

        """
        try:
            return self.pywr_to_ifc[pywr_name]
        except KeyError as exc:
            raise KeyError(
                f"Reservoir {pywr_name} not in the name map") from exc
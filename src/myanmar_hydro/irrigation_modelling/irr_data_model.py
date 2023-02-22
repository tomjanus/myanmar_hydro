"""Wrappers for structuring irrigation data described in configuration
files."""
from __future__ import annotations
from typing import Dict, List, Tuple, Optional
import pathlib
from dataclasses import dataclass, field, asdict
import copy
from myanmar_hydro.utils import read_config, save_to_json
from helpers import circular, interpolate_Kc, Months


@dataclass
class IrrigationScheme:
    """Description of a single irrigation scheme. A pywr irrigation node can
    contain one or more irrigation schemes."""
    name: str
    _data: Dict = field(repr=False, default_factory=dict)

    @property
    def area(self) -> float:
        """Get irrigation scheme data in [ha]"""
        return self._data["area [ha]"]

    @property
    def cropping_pattern(self) -> Dict:
        """Return cropping pattern in the dictionary form
        e.g.
        {"winter": {"start": "OCT","duration": 4,
                    "makeup": [[0.78, "SUMMER_RICE],
                               [0.14,"SMALL_VEG"],[0.08,"BEAN"]]},
        "summer": {"start": "FEB","duration": 4,
                   "makeup": [[0.78,"SUMMER_RICE"],
                              [0.14,"SMALL_VEG"],[0.08,"BEAN"]]},
        "monsoon": {"start": "JUN","duration": 4,
                    "makeup": [[0.46,"SESAME"],
                               [0.31,"MONSOON_RICE"],[0.23,"BEAN"]]}}
        """
        return self._data["cropping pattern"]


@dataclass
class Crop:
    """Wrapper for a crop model"""
    crop_name: str
    Kc_init: float
    Kc_mid: float
    Kc_end: float
    Yield: float
    Calorific_value: float
    Protein_frac: float
    Price: float
    
    def as_dict(self) -> Dict:
        """ Convert the Crop object to its dictionary representation, e.g.
            {"crop_name": "summer rice", "Kc_init": 1.1,
                     "Kc_mid": 1.11, "Kc_end": 1.0, "Yield": 3.905,
                     "Calorific_value: 34.5, "Protein_frac": 0.135,
                     "Price": 250.0}}
        """
        return {key: str(val) for key, val in asdict(self).items()}


@dataclass
class PywrIrrigation:
    name: str
    basin: str
    schemes: List[IrrigationScheme]

    @property
    def areas(self) -> List[float]:
        """Return list of irriation areas in [ha]"""
        return [scheme.area for scheme in self.schemes]

    @property
    def total_area(self) -> float:
        """Return total irrigation area in [ha]"""
        return sum(self.areas)

    @property
    def number_of_schemes(self) -> int:
        """ """
        return len(self.schemes)

    def exists(self, scheme_name: str) -> bool:
        """ """
        for scheme in self.schemes:
            if scheme.name == scheme_name:
                return True
        return False

    @staticmethod
    def _add_makeup(
            composition: Dict[int, Dict[str, float]],
            makeup: List[Tuple[float, str]],
            area: float, month: int) -> Dict[int, Dict[str, float]]:
        """Appends crop type and area information to the composition dictionary
        that stores information about crop composition in each month in a pywr
        irrigation scheme
        Args:
            composition
            makeup: a list of tuples containing area fraction and crop name, respectively
            area: total area of the irrigation scheme in [ha]
        """
        if not composition:
            composition = {
                month_val: {} for month_val in
                [month.value for month in Months]}
        for frac, crop in makeup:
            crop_area: float = frac * area
            try:
                composition[month][crop] = composition[month][crop] + crop_area
            except KeyError:
                composition[month][crop] = crop_area
        return composition

    @staticmethod
    def _create_weighted_Kc_vector(
            Kc_vec: Tuple[float, float, float],
            number_months: int,
            area: float) -> List[float]:
        """ """
        return [Kc * area for Kc in interpolate_Kc(number_months, Kc_vec)]

    def calculate_Kc(self, crop_database: CropDB) -> List[float]:
        """ """
        tracked_area: float = 0.0
        Kc_vec = [0.0]*len(Months)
        for irrigation in self.schemes:
            area = irrigation.area
            cropping_pattern = irrigation.cropping_pattern
            tracked_area += area
            for _, season_data in cropping_pattern.items():
                start_month = Months[season_data['start']].value
                season_duration = season_data['duration']
                for area_frac, crop_name in season_data['makeup']:
                    crop = crop_database.get_crop(crop_name)
                    if crop is None:
                        continue
                    crop_Kc = (crop.Kc_init, crop.Kc_mid, crop.Kc_end)
                    weighted_Kc = self._create_weighted_Kc_vector(
                        crop_Kc, season_duration, area_frac*area)
                    months = circular([e.value for e in Months], start_month)
                    # Iterate through the season
                    passed_months: int = 0
                    while passed_months < season_duration:
                        current_month = next(months)
                        Kc_vec[current_month-1] += weighted_Kc[passed_months]
                        passed_months += 1
        return [round(Kc/tracked_area, 4) for Kc in Kc_vec]

    def calculate_crop_composition(self) -> Tuple[float, Dict]:
        """Iterate through all individual schemes in the Pywr irrigation scheme
        and create a compound crop composition dictionary."""
        total_area: float = 0.0
        composition: Dict[int, Dict[str, float]] = {}
        for scheme in self.schemes:
            total_area += scheme.area
            cropping_pattern = scheme.cropping_pattern
            for _, season_data in cropping_pattern.items():
                start_month = Months[season_data['start']].value
                season_duration = season_data['duration']
                # Get the circular months item
                months = circular([e.value for e in Months], start_month)
                # Iterate through the season
                passed_months: int = 0
                while passed_months < season_duration:
                    current_month = next(months)
                    composition = self._add_makeup(
                        composition, season_data['makeup'], scheme.area,
                        current_month)
                    passed_months += 1
        # Normalize areas to area fractions
        composition_norm = copy.deepcopy(composition)
        for month, crop_areas in composition_norm.items():
            for crop_name, area in crop_areas.items():
                composition_norm[month][crop_name] = round(area/total_area, 3)
        return total_area, composition_norm


@dataclass
class CropDB:
    """ Wrapper for the database of crop parameters.
        Available information (fields) for each crop:
            "crop_name", "Kc_init", "Kc_mid", "Kc_end", "Yield", "Price"
        "Kc_init", "Kc_mid", "Kc_end" stand for crop coefficients for the
        initial, maturation and end growth stages, respectively (FAO35) -
        see e.g. https://www.fao.org/3/s2022e/s2022e07.htm
        Attributes:
            data: a dictionary with crop names and crop objects
    """
    _data: Dict[str, Crop] = field(default_factory=dict)

    @classmethod
    def from_file(cls, file_path: pathlib.Path) -> CropDB:
        """Instantiate the database from json config file"""
        return cls(
            {crop_name: Crop(**crop_data) for crop_name, crop_data in
                read_config(file_path).items()})

    @property
    def available_crops(self) -> List[str]:
        """ """
        return list(self._data.keys())

    def get_crop(self, crop_name: str) -> Optional[Crop]:
        """ """
        return self._data.get(crop_name)


@dataclass
class IrrigationSchemeDB:
    """ Wrapper for the database of Burmese irrigation schemes and its
    cropping patterns.
    """
    data: List[IrrigationScheme]

    @classmethod
    def from_file(cls, file_path: pathlib.Path) -> IrrigationSchemeDB:
        """Instantiate the database from json config file"""
        return cls(
            [IrrigationScheme(name, data) for name, data in
                read_config(file_path).items()])

    @property
    def schemes(self) -> List[str]:
        """ """
        return [scheme.name for scheme in self.data]

    def get_scheme(
            self, scheme_name: str) -> Optional[IrrigationScheme]:
        """ """
        for scheme in self.data:
            if scheme.name == scheme_name:
                return scheme
        return None


@dataclass
class PywrIrrigations:
    irrigations: List[PywrIrrigation]

    @classmethod
    def from_file(
            cls, file_path: pathlib.Path,
            irrigation_db: IrrigationSchemeDB) -> PywrIrrigations:
        """Instantiate the database from json config file"""
        _pywr_irrigations: List[PywrIrrigation] = []
        for pywr_irrig_name, irrig_data in read_config(file_path).items():
            schemes = [irrigation_db.get_scheme(name) for name in
                       irrig_data["Irrigations"] if
                       irrigation_db.get_scheme(name) is not None]
            pywr_irrig = PywrIrrigation(
                pywr_irrig_name, irrig_data["Basin"], schemes)
            _pywr_irrigations.append(pywr_irrig)
        return cls(_pywr_irrigations)

    def irrigation_names(self, basin: Optional[str]) -> List[str]:
        if basin:
            return [
                irrigation.name for irrigation in self.irrigations if
                irrigation.basin == basin]
        return [irrigation.name for irrigation in self.irrigations]

    def get_irrigation(self, name: str) -> Optional[PywrIrrigation]:
        for irrigation in self.irrigations:
            if irrigation.name == name:
                return irrigation
        return None

    def create_Kc_file(self, file: pathlib.Path, crop_db: CropDB) -> None:
        """Calculates Kc vectors for all irrigations in the irrigations
        attribute and saves the results to a json file.
        Args:
            file: path to a JSON file.
            crop_db: Crop database required with crop parameters required for
                calculating the Kc coefficient vectors for every crop in the
                irrigation scheme."""
        output: Dict[str, List[float]] = {}
        for irrigation in self.irrigations:
            output[irrigation.name] = irrigation.calculate_Kc(crop_db)
        # Save file to json
        save_to_json(file, output)

    def create_crop_composision_file(self, file: pathlib.Path) -> None:
        """Calculates crop composition for all irrigations in the irrigations
        attribute and saves the results to a json file."""
        output: Dict[str, Dict] = {}
        for irrigation in self.irrigations:
            irrigation_area, crop_composition = \
                irrigation.calculate_crop_composition()
            output[irrigation.name] = {}
            output[irrigation.name]['area'] = irrigation_area
            output[irrigation.name]['composition'] = crop_composition
        # Save file to json
        save_to_json(file, output)


if __name__ == '__main__':
    """ """
    # print(pywr_irrigations.irrigation_names(basin="Irrawaddy"))
    # print(pywr_irrigations.get_irrigation("Eyema_et_al_Irrigation").schemes)
    # for mya_scheme in pywr_irrigations.get_irrigation("Eyema_et_al_Irrigation").schemes:
    #     print(mya_scheme.cropping_pattern)
    # calc_area, composition = \
    #     pywr_irrigations.get_irrigation("Eyema_et_al_Irrigation").calculate_crop_composition()
    # print(calc_area, pywr_irrigations.get_irrigation("Eyema_et_al_Irrigation").total_area)
    # print(composition)
    # print(pywr_irrigations.get_irrigation("Eyema_et_al_Irrigation").calculate_Kc(crop_db))

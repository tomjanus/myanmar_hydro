""" """
from irr_data_model import CropDB, IrrigationSchemeDB, PywrIrrigations
from myanmar_hydro.utils import get_package_file


CROP_PARAMETERS_CONFIG = "config/crops/crop_parameters.json"
CROP_PATTERNS_CONFIG = "config/crops/cropping_patterns.json"
PYWR_IRRIGATIONS = "config/crops/pywr_model_irrigation.json"

KC_FILE = "config/crops/pywr_irrigation_Kc.json"
CROP_COMPOSITION_FILE = "config/crops/pywr_irrigation_crop_composition.json"


def main() -> None:
    """Calculate Kc coefficient vectors and crop composition for the pywr
    irrigation model. Save the outputs to the configuration files specified
    in: KC_FILE and CROP_COMPOSITION_FILE, respectively."""
    crop_db = CropDB.from_file(get_package_file(CROP_PARAMETERS_CONFIG))
    mya_schemes = IrrigationSchemeDB.from_file(
        get_package_file(CROP_PATTERNS_CONFIG))
    pywr_irrigations = PywrIrrigations.from_file(
        get_package_file(PYWR_IRRIGATIONS), irrigation_db=mya_schemes)

    pywr_irrigations.create_Kc_file(get_package_file(KC_FILE), crop_db)
    pywr_irrigations.create_crop_composision_file(
        get_package_file(CROP_COMPOSITION_FILE))


if __name__ == '__main__':
    main()

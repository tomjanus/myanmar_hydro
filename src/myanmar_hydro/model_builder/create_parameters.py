""" """
from typing import Tuple, Optional, Dict, Union


def create_irrigation_water_requirement_parameter(
        par_name: str, area: float, crop_composition: Dict,
        crop_db_url: str, rainfall_par: Union[str, Dict], 
        et_par: Union[str, Dict], crop_coeff: Tuple[float], 
        reference_et: float = 1.0) -> Dict:
    """ """
    par_entry = {
        par_name: {
            "type": "IrrigationWaterRequirement",
            "area": area,
            "reference_et": reference_et,
            "crop_composition": crop_composition,
            "crop_db_url": crop_db_url,
            "rainfall_parameter": rainfall_par,
            "et_parameter": et_par,
            "crop_water_factor_parameter": {
                "type": "monthlyprofile",
                "values": list(crop_coeff)
            }
        }
    }
    return par_entry


def create_dataframe_parameter(
        par_name: str, url: str, column: str,
        index_col: str = 'timestamp') -> Dict:
    """ """
    par_entry = {
        par_name: {
            "type": "dataframeparameter",
            "url": url,
            "index_col": index_col,
            "column": column
        }
    }
    return par_entry


def create_recorder_threshold_parameter(
        par_name: str, recorder_name: str, threshold: float,
        predicate: str = "GT",
        values: Tuple[float, float] = (0, 1)) -> Dict:
    """Creates a `RecorderThreshold` parameter that returns one of two values
    depending on a Recorder value and a threshold"""
    par_entry = {
        par_name: {
            "type": "RecorderThreshold",
            "recorder": recorder_name,
            "threshold": threshold,
            "predicate": predicate,
            "values": list(values)
        }
    }
    return par_entry


def create_agg_parameter(
        par_name: str, parameters: Tuple[str],
        agg_func: str = "product") -> Dict:
    """ Creates an `AggregatedParameter`"""
    par_entry = {
        par_name: {
            "type": "aggregatedparameter",
            "agg_func": agg_func,
            "parameters": list(parameters)
        }
    }
    return par_entry


def create_constant_parameter(par_name: str, value: float) -> Dict:
    """ """
    par_entry = {
        par_name: {
            "type": "constant",
            "value": value
        }
    }
    return par_entry


def create_res_abs_restriction_par(
        par_name: str, storage_node: str, 
        control_curves: Optional[Tuple[float, ...]] = (0.50, 0.30),
        values: Optional[Tuple[float, ...]] = (1.0, 1.0, 0.7, 0.0)) -> Dict:
    """Create abstraction restriction parameter based on """
    par_entry = {
        par_name: {
            "type": "ControlCurveInterpolatedParameter",
            "storage_node": storage_node,
            "control_curves": list(control_curves),
            "values": list(values)
        }
    }
    return par_entry
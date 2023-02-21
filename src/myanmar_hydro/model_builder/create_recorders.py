"""A collection of simple wrappers for adding recorders required in the Myanmar
water resources mdoels."""
from typing import Tuple


def create_node_deficit_recorder(
        rec_name: str, node_name: str,
        is_constraint: bool = False) -> dict:
    """Creates a simple node deficit recorder with a specified name for a given
    node. The recorder is intended to measure deficits in agricultural and
    potable water abstraction nodes."""
    rec_entry = {
        rec_name: {
            "type": "NumpyArrayNodeDeficitRecorder",
            "node": node_name,
            "is_constraint": is_constraint
        }
    }
    return rec_entry


def create_rolling_mean_nodeflow_recorder(
        rec_name: str, node_name: str,
        number_of_timesteps: int,
        is_constraint: bool = False) -> dict:
    """Crates a simple rolling mean recorder to record the mean flow over the
    previous n time steps. The recorder is intender to be used in setting up
    water abstractions. If the rolling mean falls below some value, abstraction
    is restricted."""
    rec_entry = {
        rec_name: {
            "type": "RollingMeanFlowNodeRecorder",
            "node": node_name,
            "timesteps": number_of_timesteps,
            "is_constraint": is_constraint
        }
    }
    return rec_entry


def create_relative_crop_yield_recorder(
        rec_name: str, node_names: Tuple[str],
        agg_fun: str = "mean") -> dict:
    """Creates a recorder for the calculation of a relative crop yield.
    Requires a custom crop recorder."""
    rec_entry = {
        rec_name: {
            "type": "RelativeCropYieldRecorder",
            "nodes": list(node_names),
            "temporal_agg_func": agg_fun
        }
    }
    return rec_entry


def create_numpy_array_recorder(rec_name: str, node_name: str) -> dict:
    """ """
    rec_entry = {
        rec_name: {
            "type": "NumpyArrayNodeRecorder",
            "node": node_name
        }
    }
    return rec_entry

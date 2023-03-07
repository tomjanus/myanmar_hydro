""" """
from typing import Dict, Optional, List, Union, Callable
from functools import partial
import copy
import pathlib
import logging
from .coordinates import Coordinate, Segment
from .json_builder import JSONModelBuilder
from .utils import (
    evap_par_from_node, rain_par_from_node, create_position_entry,
    get_coordinate_from_node)
from .create_parameters import (
    create_irrigation_water_requirement_parameter,
    create_res_abs_restriction_par,
    create_recorder_threshold_parameter,
    create_agg_parameter,
    create_constant_parameter)
from .create_recorders import create_rolling_mean_nodeflow_recorder
from .modifiers import modify_return_node_data, add_max_flow
from .create_nodes import (
    create_agg_node, create_res_node, create_link_node)


# Set up module logger
logFormatter = logging.Formatter(fmt=' %(name)s :: %(levelname)s :: %(message)s')
loggerName = pathlib.Path(__file__).stem
logger = logging.getLogger(loggerName)
logger.setLevel(logging.DEBUG)
# create console handler
consoleHandler = logging.StreamHandler()
consoleHandler.setLevel(logging.WARNING)
consoleHandler.setFormatter(logFormatter)
# Add console handler to logger
logger.addHandler(consoleHandler)


def add_coordinates_to_rain_evap_nodes(
        model: Dict, dist: float = 7_000) -> Dict:
    """ Model transformation (add coordinates to nodes that do not have 
        coordinates). It is assumed that, in our case, only rain and evaporation
        nodes do not have coordinates.
    """

    def _get_neighbouring_node(node_name: str, model: Dict) -> Optional[Dict]:
        """ NOTE: Only applies to nodes that only have either one downstream
        connection or one upstream connection """
        edges = copy.deepcopy(model['edges'])
        for edge in edges:
            try:
                edge.remove(node_name)
            except ValueError:
                continue
            else:
                neighbouring_node_name: str = edge[0]
                break
        for node in model['nodes']:
            if node['name'] == neighbouring_node_name:
                return node
        return None

    # Iterate through all the nodes
    for node in model['nodes']:
        if "position" not in node:
            # Add position based on the neighbouring node position
            node_name: str = node['name']
            neighbouring_node = \
                _get_neighbouring_node(node_name, model)
            if neighbouring_node is None:
                continue
            neighbouring_node_coord: Optional[Coordinate] = \
                get_coordinate_from_node(neighbouring_node)
            if neighbouring_node_coord is None:
                continue
            node_coord = neighbouring_node_coord.offset_polar(
                radius_m=dist, theta_deg=Coordinate.random_degree())
            position_entry = create_position_entry(node_coord)
            node['position'] = position_entry
    return model


def add_crop_demands(
        model: Dict, basin: str,
        crop_coefficients: Dict[str, List[float]],
        irrigation_config: Dict[str, List[Dict[str, str]]],
        irrigation_scheme_param: Dict, crop_db_url: str) -> Dict:
    """ """
    # Get the list of irrigation schemes to update
    irrigation_list: List[str] = irrigation_config[basin]
    model_builder = JSONModelBuilder(model)
    for irrigation in irrigation_list:
        irrigation_name: str = irrigation['name']
        max_flow_par_name: str = irrigation['max_flow']
        rain_et_node: str = irrigation['rain_et']
        irrig_max_flow_par: Optional[Dict] = \
            model_builder.get_parameter(max_flow_par_name)
        if not irrig_max_flow_par:
            logger.error("Parameter %s not found", max_flow_par_name)
            continue
        # Collect information for the custom irrigation demand parameter
        par_name: str = max_flow_par_name
        area: float = irrigation_scheme_param[irrigation_name]['area']
        crop_composition: Dict = \
            irrigation_scheme_param[irrigation_name]['composition']
        rainfall_par: Union[str, Dict] = rain_par_from_node(rain_et_node)
        et_par: Union[str, Dict] = evap_par_from_node(rain_et_node)
        crop_coeff: List[float] = crop_coefficients[irrigation_name]
        # Construct custom irrigation demand parameter
        wat_req_par = create_irrigation_water_requirement_parameter(
            par_name, area, crop_composition, crop_db_url, 
            rainfall_par, et_par, crop_coeff)
        # Replace irrigation demand node max_flow parameter with the new 
        # custom irrigation parameter
        if irrig_max_flow_par is None:
            logger.error(
                "max flow parameter for irrigation %s could not be found", 
                irrigation)
        model_builder.add_parameter(wat_req_par, replace=True)
    return model_builder.model


def modify_irrig_returns(
        model: Dict, basin: str,
        irrigation_config: Dict[str, List[Dict[str, str]]],
        return_fraction: float = 0.2) -> Dict:
    """ Changes irrigation returns from catchment nodes with max flow determined
    by a parameter to input nodes accompanied with aggregated nodes setting up
    a proportion of flow."""
    irrigation_list: List[str] = irrigation_config[basin]
    model_builder = JSONModelBuilder(model)
    for irrigation in irrigation_list:
        irrigation_name: str = irrigation['name']
        return_node_name: str = irrigation['return']
        # Check if the return node exists in the network
        return_node: Optional[Dict] = model_builder.get_node(return_node_name)
        if return_node is None:
            logger.error("Node %s not found", return_node_name)
            continue
        # Create a new return node and replace the existing one
        node_mod = model_builder.modify(
            input_data=return_node, modification_fun=modify_return_node_data)
        model_builder.add_node(node_mod, replace=True)
        # Add aggregated node
        agg_node_nodes = [irrigation_name, return_node_name]
        agg_node_factors = [1, return_fraction]
        agg_node_name: str = return_node_name + "__agg"
        agg_node = create_agg_node(
            agg_node_name, agg_node_nodes, agg_node_factors)
        model_builder.add_node(agg_node, replace=True)
        # Remove the agg parameter
        agg_par_name: str = "__" + return_node_name + "__"
        model_builder.remove_parameter(agg_par_name)
    return model_builder.model


def riv_to_res_abstractions(
        model: Dict, res_config: Dict[str, List[Dict]],
        basin: str) -> Dict:
    """Convert river abstractions to abstractions from reservoirs
    for selected abstraction nodes"""
    model_builder = JSONModelBuilder(model)
    for irr_dict in res_config[basin]:
        for irr_name, irr_data in irr_dict.items():
            split_node_name: str = irr_data['split_node']
            res_node_name: str = irr_data["reservoir_node"]
            split_node: Optional[Dict] = \
                model_builder.get_node(split_node_name)
            rivergauge_node_name: str = irr_data['rivergauge_node']
            rivergauge_node: Optional[Dict] = \
                model_builder.get_node(rivergauge_node_name)
            if split_node is None:
                logger.error("Node %s not found", split_node_name)
                continue
            if rivergauge_node is None:
                logger.error("Node %s not found", rivergauge_node_name)
                continue
            # Create reservoir node
            res_vol = irr_data['reservoir']['volume']
            res_node = create_res_node(
                res_node_name, max_vol=res_vol,
                position=split_node['position'], init_vol=res_vol,
                min_vol=0, cost=None)
            # Calculate coordintes of the spill node and the overflow node
            res_coord = get_coordinate_from_node(res_node)
            rivergauge_coord = get_coordinate_from_node(rivergauge_node)
            res_rivergauge_seg = Segment(res_coord, rivergauge_coord)
            offset_overflow = 0.015
            offset_spill = -0.015
            coord_overflow_seg = res_rivergauge_seg.perpendicular().\
                set_length(offset_overflow)
            coord_spill_seg = res_rivergauge_seg.perpendicular().\
                set_length(offset_spill)
            coord_overflow = coord_overflow_seg.end
            coord_spill = coord_spill_seg.end
            # Create a spill node
            spill_node_name = res_node_name + "_Spill"
            spill_node = create_link_node(
                node_name=spill_node_name, 
                position=create_position_entry(coord_spill), cost=10)
            # Create an overflow node
            overflow_node_name = res_node_name + "_Overflow"
            overflow_node = create_link_node(
                node_name=overflow_node_name, 
                position=create_position_entry(coord_overflow), cost=1)
            # Create edges
            res_spill_edge = [res_node_name, spill_node_name]
            res_overflow_edge = [res_node_name, overflow_node_name]
            spill_rivergauge_edge = [spill_node_name, rivergauge_node_name]
            overflow_rivergauge_edge = [overflow_node_name, rivergauge_node_name]
            # Put all the shit together with model_builder
            model_builder.remove_node(split_node)
            model_builder.remove_edge(split_node_name, rivergauge_node_name)
            model_builder.replace_node_in_edges(split_node_name, res_node_name)
            for node in [res_node, overflow_node, spill_node]:
                model_builder.add_node(node)
            for edge in [res_spill_edge, res_overflow_edge, 
                         spill_rivergauge_edge, overflow_rivergauge_edge]:
                model_builder.add_edge(edge[0], edge[1])
    return model_builder.model


def parameterize_irr_abstractions(
        model: Dict, basin: str, 
        irrigation_config: Dict[str, List[Dict[str, str]]],
        mrf_config: Dict[str, Dict[str, Dict[str, float]]]) -> Dict:
    """Configure operating rules and abstraction parameterizations of irrigation
    schemes in pywr models. The parameterizations are given in config files
    supplied as arguments. Three different types of irrigation abstraction are
    considered: River, HP Reservoir, Agricultural Reservoir
    """

    def _parameterize_hp_res_abs(
            irrigation: Dict,
            mrf: Dict,
            model_builder: JSONModelBuilder,
            ) -> None:
        """Create abstraction restriction logic for irrgations abstracting
        directly from reservoirs that additionally work as hydroelectric
        reservoirs"""
        # Process inputs
        irr_abstraction_name = irrigation['abstraction']
        irr_demand_name = irrigation['max_flow']
        irr_restriction_name = irr_abstraction_name + '_Restriction'
        abstraction_node: Optional[Dict] = \
            model_builder.get_node(irr_abstraction_name)
        if abstraction_node is None:
            logger.error("Node %s not found", irr_abstraction_name)
            return
        # Create abstraction 'limiter' parameter with DEFAULT parameter
        abstr_limiter_par: Dict = create_res_abs_restriction_par(
            par_name=irr_restriction_name,
            storage_node=irrigation['reservoir'],
            control_curves=(0.50, 0.30),
            values=(1.0, 1.0, 0.7, 0.0))
        # Create aggregate 'abstraction max flow' parameter
        irr_restriction_flow = irr_abstraction_name + '_Flow'
        irr_max_flow_par: Dict = create_agg_parameter(
            par_name=irr_restriction_flow,
            parameters=(irr_restriction_name, irr_demand_name),
            agg_func="product")
        # Create a max_flow value modifier for the abstraction link node
        max_flow_adder = partial(add_max_flow, max_flow=irr_restriction_flow,
                                 inplace=True)
        # Apply the modificification functions with the `model_builder` object
        model_builder.add_parameter(abstr_limiter_par)
        model_builder.add_parameter(irr_max_flow_par)
        model_builder.modify(abstraction_node, max_flow_adder)


    def _parametererize_river_abs(
            irrigation: Dict, 
            mrf: Dict,
            model_builder: JSONModelBuilder) -> None:
        """ Create irrigation abstraction logic for abstractions from river
        sections"""
        rivergauge_node_name: str = irrigation['rivergauge']
        # Skip river abstraction nodes that do not supply a rivergauge node
        # These river abstractions are assumed to not be constrained by flow
        # regime in the river.
        if rivergauge_node_name is None:
            return
        abstr_node_name: str = irrigation['abstraction']
        irr_demand_name = irrigation['max_flow']
        abstraction_node: Optional[Dict] = \
            model_builder.get_node(abstr_node_name)
        if abstraction_node is None:
            logger.error("Node %s not found", abstr_node_name)
            return
        # Create a rollingmean recorder on the rivergauge node with default
        # argumments: time_step = 3
        roll_mean_rec_name: str = \
            "__" + rivergauge_node_name + "__:rolling_mean"
        roll_mean_rec: Dict = create_rolling_mean_nodeflow_recorder(
            rec_name=roll_mean_rec_name,
            node_name=rivergauge_node_name,
            number_of_timesteps=3,
            is_constraint=False)
        # Create abstraction restriction 'recorderthreshold' parameter
        abstr_restr_par_name: str = abstr_node_name + "_Restriction"
        threshold: float = mrf[rivergauge_node_name]["0.1"]
        abstr_restr_par: Dict = create_recorder_threshold_parameter(
            par_name=abstr_restr_par_name,
            recorder_name=roll_mean_rec_name,
            threshold=threshold,
            predicate="GT",
            values=(0, 1))
        # Create aggregate 'abstraction max flow' parameter
        irr_restriction_flow = abstr_node_name + '_Flow'
        irr_max_flow_par: Dict = create_agg_parameter(
            par_name=irr_restriction_flow,
            parameters=(abstr_restr_par_name, irr_demand_name),
            agg_func="product")
        # Create a max_flow value modifier for the abstraction link node
        max_flow_adder = partial(add_max_flow, max_flow=irr_restriction_flow,
                                 inplace=True)
        # Apply the modificification functions with the `model_builder` object
        model_builder.add_recorder(roll_mean_rec)
        model_builder.add_parameter(abstr_restr_par)
        model_builder.add_parameter(irr_max_flow_par)
        model_builder.modify(abstraction_node, max_flow_adder)


    def _parameterize_agri_res_abs(
            irrigation: Dict,
            mrf: Dict,
            model_builder: JSONModelBuilder) -> None:
        """ """
        print("Parameterizing agricultural reservoir abstraction")
        # Process inputs
        abstr_node_name: str = irrigation['abstraction']
        rivergauge_node_name: str = irrigation['rivergauge']
        irr_demand_name: str = irrigation['max_flow']
        irr_restriction_name: str = abstr_node_name + '_Restriction'
        res_node_name = irrigation['reservoir']
        overflow_node_name: str = res_node_name + "_Overflow"
        abstraction_node: Optional[Dict] = \
            model_builder.get_node(abstr_node_name)
        overflow_node: Optional[Dict] = \
            model_builder.get_node(overflow_node_name)
        if abstraction_node is None:
            logger.error("Node %s not found", abstr_node_name)
            return
        if overflow_node is None:
            logger.error("Node %s not found", overflow_node_name)
            return
        # 1. Create abstraction structure from reservoir via overflow
        overflow_limiter_par_name: str = res_node_name + "_Overflow:Restriction"
        overflow_max_par_name: str = res_node_name + "_Overflow:MaxFlow"
        overflow_par_name: str = res_node_name + "_Overflow:Flow"
        overflow_limiter_par: Dict = create_res_abs_restriction_par(
            par_name=overflow_limiter_par_name,
            storage_node=irrigation['reservoir'],
            control_curves=(0.30, 0.10),
            values=(1.0, 1.0, 0.7, 0.0))
        overflow_max_par: Dict = create_constant_parameter(
            par_name=overflow_max_par_name,
            value = irrigation['max_overflow'])
        overflow_par: Dict = create_agg_parameter(
            par_name=overflow_par_name,
            parameters=(overflow_limiter_par_name, overflow_max_par_name),
            agg_func="product")
        overflow_max_flow_adder = partial(
            add_max_flow, max_flow=overflow_par_name, inplace=True)
        # 2. Create irrigation abstraction structure        
        # Create a rollingmean recorder on the rivergauge node with default
        # argumments: time_step = 3
        rivergauge_node_name: str = irrigation['rivergauge']
        roll_mean_rec_name: str = \
            "__" + rivergauge_node_name + "__:rolling_mean"
        roll_mean_rec: Dict = create_rolling_mean_nodeflow_recorder(
            rec_name=roll_mean_rec_name,
            node_name=rivergauge_node_name,
            number_of_timesteps=3,
            is_constraint=False)
        # Create abstraction restriction 'recorderthreshold' parameter
        abstr_restr_par_name: str = abstr_node_name + "_Restriction"
        threshold: float = mrf[rivergauge_node_name]["0.1"]
        abstr_restr_par: Dict = create_recorder_threshold_parameter(
            par_name=abstr_restr_par_name,
            recorder_name=roll_mean_rec_name,
            threshold=threshold,
            predicate="GT",
            values=(0, 1))
        # Create aggregate 'abstraction max flow' parameter
        irr_restriction_flow = abstr_node_name + '_Flow'
        irr_max_flow_par: Dict = create_agg_parameter(
            par_name=irr_restriction_flow,
            parameters=(abstr_restr_par_name, irr_demand_name),
            agg_func="product")
        # Create a max_flow value modifier for the abstraction link node
        irr_max_flow_adder = partial(
            add_max_flow, max_flow=irr_restriction_flow, inplace=True)
         # Apply the modificification functions with the `model_builder` object
        model_builder.add_parameter(overflow_limiter_par)
        model_builder.add_parameter(overflow_max_par)
        model_builder.add_parameter(overflow_par)
        model_builder.modify(overflow_node, overflow_max_flow_adder)
        model_builder.add_recorder(roll_mean_rec)
        model_builder.add_parameter(abstr_restr_par)
        model_builder.add_parameter(irr_max_flow_par)
        model_builder.modify(abstraction_node, irr_max_flow_adder)

    abstraction_callers: Dict[str, Callable] = {
        "River": _parametererize_river_abs,
        "HP Reservoir": _parameterize_hp_res_abs,
        "Agricultural Reservoir": _parameterize_agri_res_abs}
    model_builder = JSONModelBuilder(model)
    irrigation_list: List[str] = irrigation_config[basin]
    mrf_config_basin = mrf_config[basin]
    for irrigation in irrigation_list:
        irrigation_name: str = irrigation['name']
        irrigation_abstr: str = irrigation["abstraction_source"]
        # Make a modification
        abstraction_callers[irrigation_abstr](
            irrigation, mrf_config_basin, model_builder)
    return model_builder.model


if __name__ == "__main__":
    ...
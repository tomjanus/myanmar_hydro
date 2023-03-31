""" """
from typing import Dict
import os
import numpy as np
import json
from pywr.parameters import (
    Parameter, load_dataframe, load_parameter, AbstractInterpolatedParameter)
from pywr.parameter_property import parameter_property
from pywr.parameters._parameters import wrap_const
from scipy.interpolate import interp1d
from scipy import stats


def load_json(json_file: str) -> Dict:
    """ """
    with open(json_file, 'r', encoding='utf-8') as file_handler:
        data = json.load(file_handler)
    return data


class InterpolatedFlowParameter(AbstractInterpolatedParameter):
    """
    Generic interpolation parameter for a non-storage node:

    It interpolates a value based on node flow at previous timestep
    """
    def __init__(self, model, node, x, y, interp_kwargs=None, **kwargs):
        super().__init__(model, x, y, interp_kwargs, **kwargs)
        self._node = node

    def _value_to_interpolate(self, ts, scenario_index):
        return max(self._node.prev_flow[scenario_index.global_id], 0)

    @classmethod
    def load(cls, model, data):
        node = model._get_node_from_ref(model, data.pop("node"))
        volumes = np.array(data.pop("flows"))
        values = np.array(data.pop("values"))
        kind = data.pop("kind", "linear")
        return cls(model, node, volumes, values, interp_kwargs={'kind': kind})


InterpolatedFlowParameter.register()


class DistributionParameter(Parameter):
    """ Parameter based on `scipy.stats` distributions.

    Parameters
    ==========
    distribution : instance of `scipy.stats` distribution.
        The distribution to use for generating the parameter values.
    scenario : `pywr.core.Scenario`
    sampling_method : str
    random_state : None or int
    """
    def __init__(self, model, distribution, scenario, *args, sampling_method='random', random_state=None,
                 lower_quantile=0.01, upper_quantile=0.99, **kwargs):

        super().__init__(model, *args, **kwargs)

        self.distribution = distribution
        self.scenario = scenario
        self.sampling_method = sampling_method
        self.random_state = random_state
        self.lower_quantile = lower_quantile
        self.upper_quantile = upper_quantile
        # internal variable for storing the sampled variables for each scenario
        self._values = None
        self._scenario_index = None

    def setup(self):
        super().setup()

        if self.scenario is not None:
            self._scenario_index = self.model.scenarios.get_scenario_index(self.scenario)

    def reset(self):

        nscenarios = self.scenario.size

        if self.sampling_method == 'random':
            self._values = self.distribution.rvs(size=nscenarios, random_state=self.random_state)
        elif self.sampling_method == 'quantiles':
            # Linear distribution of quantiles
            quantiles = np.linspace(self.lower_quantile, self.upper_quantile, nscenarios)
            # Generate values
            self._values = self.distribution.ppf(quantiles)
        else:
            raise ValueError('Sampling method "{}" not recognised.'.format(self.sampling_method))

    def value(self, ts, scenario_index):
        return self._values[scenario_index.indices[self._scenario_index]]

    @classmethod
    def load(cls, model, data):
        scenario = data.pop('scenario', None)
        if scenario is not None:
            scenario = model.scenarios[scenario]

        distribution_data = data.pop('distribution')
        distribution_name = distribution_data.pop('name')
        distribution = getattr(stats, distribution_name)(**distribution_data)

        return cls(model, distribution=distribution, scenario=scenario, **data)


DistributionParameter.register()


class AnnualInterpolationParameter(Parameter):
    def __init__(self, model, parameters, *args, interp_kwargs=None, **kwargs):
        super().__init__(model, *args, **kwargs)
        self.parameters = parameters
        for param in parameters.values():
            self.children.add(param)

        self.interp = None
        default_interp_kwargs = dict(kind='linear', bounds_error=True)
        if interp_kwargs is not None:
            # Overwrite or add to defaults with given values
            default_interp_kwargs.update(interp_kwargs)
        self.interp_kwargs = default_interp_kwargs

    def _value_to_interpolate(self, ts, scenario_index):
        raise NotImplementedError()

    def value(self, ts, scenario_index):

        x = []
        y = []
        for year, param in sorted(self.parameters.items()):
            x.append(year)
            y.append(param.get_value(scenario_index))

        interp = interp1d(x, y, **self.interp_kwargs)
        return interp(ts.year)

    @classmethod
    def load(cls, model, data):

        parameters_data = data.pop("parameters")
        parameters = {}
        for year, pdata in parameters_data.items():
            parameter = load_parameter(model, pdata)
            parameters[int(year)] = (wrap_const(model, parameter))

        return cls(model, parameters=parameters, **data)


AnnualInterpolationParameter.register()


class MonthlyDataFrameParameter(Parameter):
    def __init__(self, model, dataframe, scenarios, *args, **kwargs):
        super().__init__(model, *args, **kwargs)

        self.dataframe = dataframe
        self.scenarios = scenarios
        self._df_index = 0
        self._scenario_indices = []

    def setup(self):
        super().setup()
        self._scenario_indices = []
        for i, scenario in enumerate(self.scenarios):
            self._scenario_indices.append(
                self.model.scenarios.get_scenario_index(scenario))

            level_length = len(self.dataframe.columns.levels[i])
            if level_length != scenario.size:
                raise ValueError('The size of multiindex level {} is not equal to the size of scenario "{}" ({}).'.format(
                    level_length, scenario.name, scenario.size
                ))

    def reset(self):
        super().reset()
        self._df_index = 0

    def value(self, ts, scenario_index):

        for i in range(self._df_index, len(self.dataframe)):
            df_ts = self.dataframe.index[i]
            if df_ts.year != ts.year and df_ts.month != ts.month:
                self._df_index = i
                break

        scenario_slice = []
        scenario_indices = scenario_index.indices
        for scenario, index in zip(self.scenarios, self._scenario_indices):
            j = scenario_indices[index]
            scenario_slice.append(j)

        return self.dataframe.loc[df_ts, tuple(scenario_slice)]

    @classmethod
    def load(cls, model, data):
        scenarios = data.pop('scenarios', [])
        scenario_instances = []
        for scenario in scenarios:
            scenario_instances.append(model.scenarios[scenario])
        df = load_dataframe(model, data)
        return cls(model, df, scenarios=scenario_instances, **data)


MonthlyDataFrameParameter.register()


class RollingCountOfIndexParameter(Parameter):
    """Compute the rolling count of an index parameter.
    """
    def __init__(self, model, index_parameter, window, **kwargs):
        super().__init__(model, **kwargs)
        self.index_parameter = index_parameter
        self.children.add(index_parameter)
        self.window = window

    def reset(self):
        super().reset()
        self._memory = [[] for si in self.model.scenarios.combinations]

    def value(self, ts, scenario_index):

        memory = self._memory[scenario_index.global_id]

        index = self.index_parameter.get_index(scenario_index)
        memory.append(index*ts.days)
        if len(memory) > self.window:
            memory.pop(0)

        return np.sum(memory)

    @classmethod
    def load(cls, model, data):
        index_parameter = load_parameter(model, data.pop('index_parameter'))
        return cls(model, index_parameter, **data)


RollingCountOfIndexParameter.register()


class IrrigationWaterRequirementParameter(Parameter):
    """Simple irrigation water requirement model. """
    # Remove parameters from the parameter tree to avoid recursion in
    # in parameter execution
    rainfall_parameter = parameter_property("_rainfall_parameter")
    et_parameter = parameter_property("_et_parameter")
    crop_water_factor_parameter = \
        parameter_property("_crop_water_factor_parameter")

    def __init__(
            self, model, rainfall_parameter, et_parameter,
            crop_water_factor_parameter, crop_db: Dict, area,
            crop_composition: Dict,
            reference_et,
            application_efficiency=0.8, conveyance_efficiency=0.7, **kwargs):
        super().__init__(model, **kwargs)

        self._rainfall_parameter = None
        self._et_parameter = None
        self._crop_water_factor_parameter = None
        # Add support for a 12 element and for one composition across all months
        twelve_months = [str(i) for i in range(1, 13)]
        if list(crop_composition.keys()) != twelve_months:
            # Assume that a dictionary of month frac compositions for a
            # representative month has been provided
            crop_composition = {
                month: crop_composition.copy() for month in twelve_months}
        self.crop_db = crop_db
        self.crop_composition = crop_composition
        self.rainfall_parameter = rainfall_parameter
        self.et_parameter = et_parameter
        self.crop_water_factor_parameter = crop_water_factor_parameter
        self.area = area
        self.reference_et = reference_et
        self.application_efficiency = application_efficiency
        self.conveyance_efficiency = conveyance_efficiency
        # Add unit conversion coefficient TODO: Make it a field in the parameter
        self.unit_conversion = 1e-5  # Assumes evaporation and rain in mm/d
        # and area in ha

    def _ave_crop_field(
            self, crop_frac_dict: Dict[str, float], field: str) -> float:
        """Calculate average field value (for all crops in a given month) 
        based on their individual yield values and areas occupied in the 
        irrigation scheme"""
        crop_yields = [
            self.crop_db[crop_name][field] for crop_name in crop_frac_dict]
        crop_area_fractions = [frac for frac in crop_frac_dict.values()]
        return sum(map(lambda y, f: y * f, crop_yields, crop_area_fractions))

    def ave_crop_yield(self, crop_frac_dict: Dict[str, float]) -> float:
        """Calculate fraction area weighted crop yield for a given month based
        on the crop composition cultivated in this month"""
        return self._ave_crop_field(crop_frac_dict, "Yield")

    def ave_crop_value(self, crop_frac_dict: Dict[str, float]) -> float:
        """Calculate fraction area weighted crop value for a given month based
        on the crop composition cultivated in this month"""
        return self._ave_crop_field(crop_frac_dict, "Price")

    def value(self, timestep, scenario_index):
        """Calculate the irrigation demand (requirement) at each timestep"""
        effective_rainfall = self.rainfall_parameter.get_value(scenario_index)
        evap = self.et_parameter.get_value(scenario_index)
        crop_water_factor = \
            self.crop_water_factor_parameter.get_value(scenario_index)
        # Calculate crop water requirement
        if effective_rainfall > crop_water_factor * evap:
            # No crop water requirement if there is enough rainfall
            crop_water_requirement = 0.0
        else:
            # Irrigation required to meet shortfall in rainfall
            crop_water_requirement = (
                crop_water_factor * evap - effective_rainfall) * self.area * \
                    self.unit_conversion
        # Calculate overall efficiency
        efficiency = self.application_efficiency * self.conveyance_efficiency
        try:
            irrigation_water_requirement = crop_water_requirement / efficiency
        except ZeroDivisionError:
            irrigation_water_requirement = 0.0
        return irrigation_water_requirement

    def ave_observed_crop_yield(
            self, curtailment_ratio: float, month: int) -> float:
        """ """
        crop_frac_dict = self.crop_composition[str(month)]
        yield_per_area: float = self.ave_crop_yield(crop_frac_dict)
        return self.area * yield_per_area * curtailment_ratio

    @classmethod
    def load(cls, model, data):
        rainfall_parameter = load_parameter(model, data.pop(
            'rainfall_parameter'))
        et_parameter = load_parameter(model, data.pop(
            'et_parameter'))
        cwf_parameter = load_parameter(model, data.pop(
            'crop_water_factor_parameter'))
        crop_db_url = data.pop("crop_db_url")
        if not os.path.isabs(crop_db_url) and model.path is not None:
            crop_db_url = os.path.join(model.path, crop_db_url)
        crop_db = load_json(crop_db_url)
        return cls(
            model, rainfall_parameter, et_parameter, cwf_parameter,
            crop_db, **data)


IrrigationWaterRequirementParameter.register()


class OgeeSpillwayParameter(Parameter):
    """Calculate the discharge of a reservoir equipped with Ogee spillway
    given the reservoir water level and overflow parameters.
    
    Note: We assume that the approach velocity (dynamic) head is equal to zero.
    This valid for sufficiently deep reservoir in which the height of the 
    spillway above reservoir floor (h) >= 1.33 Hd where Hd is the level of water
    above the spillway. Under this assumption and assuming that the upstream
    face of the spillway is vertical and there's no downstream submergence, 
    C = 2.2.
    
    For simplicity, we assume that the effective length of the Ogee spillway
    equals the net clear length of the spillway crest.
    If we keep all units SI and C is in [m^0.5/s], then the discharge is 
    calculated in m3/s. A conversion factor of 0.0864 converts m3/s to Mm3/d.
    """
    # Remove parameters from the parameter tree to avoid recursion in
    # in parameter execution
    water_elev_parameter = parameter_property("_water_elev_parameter")
    crest_level = parameter_property("_crest_level")
    
    def __init__(
            self, model, des_head: float, crest_length: float,
            crest_level, water_elev_parameter,
            unit_conversion: float = 0.0864, 
            dis_coeff: float = 2.2, *args, **kwargs) -> None:
        super().__init__(model, *args, **kwargs)
        self._water_elev_parameter = None
        self._crest_level = None
        # Assign attribute values
        self.dis_coeff = dis_coeff
        self.des_head = des_head
        self.crest_length = crest_length
        self.crest_level = crest_level
        self.water_elev_parameter = water_elev_parameter
        self.unit_conversion = unit_conversion
        
    @classmethod
    def load(cls, model, data):
        dis_coeff = data.pop("dis_coeff", 2.2)
        crest_length = data.pop("crest_length", None)
        crest_level = load_parameter(
            model, data.pop("crest_level"))
        des_head = data.pop("des_head")
        unit_conversion = data.pop("unit_conversion", 0.0864)
        water_elev_parameter = load_parameter(
            model, data.pop("water_elev_parameter"))

        return cls(
            model, des_head, crest_length, crest_level, 
            water_elev_parameter, unit_conversion, dis_coeff)
        
    def _discharge_coeff(self, head: float) -> float:
        """Reduce discharge coefficient if head below the discharge head"""
        return max(
            1.7, self.dis_coeff * (head/self.des_head)**(0.12))
        
    def value(self, ts, scenario_index) -> float:
        """Calculate discharge at each time-step"""
        head = max(self.water_elev_parameter.get_value(scenario_index) -
                   self.crest_level.get_value(scenario_index), 0.0)
        dis_coeff = self._discharge_coeff(head)
        q_dis = dis_coeff * self.crest_length * head**(1.5) * \
            self.unit_conversion
        return q_dis


OgeeSpillwayParameter.register()
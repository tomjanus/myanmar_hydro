from typing import Optional
import pandas
import numpy as np

from pywr.recorders import (
    Recorder, NumpyArrayNodeRecorder, NodeRecorder,
    NumpyArrayParameterRecorder, Aggregator, NumpyArrayStorageRecorder)
from pywr.parameters import load_parameter
from scipy import stats
from scipy.interpolate import interp1d
from matplotlib import pyplot as plt


class RelativeCropYieldRecorder(Recorder):
    """Relative crop yield recorder.
    This recorder computes the mass of crops produced in each time step based on 
    a curtailment ratio between a node's actual flow and it's `max_flow`
    expected flow. It is assumed the `max_flow` parameter is an
    `AggregatedParameter` containing only `IrrigationWaterRequirementParameter` 
    parameters.
    """

    def __init__(self, model, nodes, crop_cultivation_steps, **kwargs):
        temporal_agg_func = kwargs.pop('temporal_agg_func', 'mean')
        super().__init__(model, **kwargs)

        for node in nodes:
            max_flow_param = node.max_flow
            self.children.add(max_flow_param)

        self.nodes = nodes
        self.crop_cultivation_steps = crop_cultivation_steps
        self._temporal_aggregator = Aggregator(temporal_agg_func)
        self.data: Optional[np.ndarray] = None

    def setup(self):
        # Number of scenarios
        ncomb = len(self.model.scenarios.combinations)
        # Number of timesteps in the simulation
        nts = len(self.model.timestepper)
        self.data = np.zeros((nts, ncomb))

    def reset(self):
        self.data[:, :] = 0.0

    def after(self):
        """ """
        ts = self.model.timestepper.current
        self.data[ts.index, :] = 0
        norm_yield = 0

        for node in self.nodes:
            crop_aggregated_parameter = node.max_flow
            actual = node.flow
            requirement = np.array(crop_aggregated_parameter.get_all_values())
            # Divide non-zero elements
            curtailment_ratio = np.divide(
                actual, requirement, out=np.zeros_like(actual), 
                where=requirement != 0)

            for parameter in crop_aggregated_parameter.parameters:
                crop_yield = parameter.ave_observed_crop_yield(
                    curtailment_ratio, ts.month) / self.crop_cultivation_steps
                # Increment effective yield, scaled by the first crop's revenue
                norm_yield += crop_yield

                if requirement.all() < 0.00001:
                    self.data[ts.index, :] = np.nan
                else:
                    self.data[ts.index, :] = norm_yield

    def values(self):
        """Compute a value for each scenario using `temporal_agg_func`.
        """
        new_data = np.array(self.data)[~np.isnan(self.data).any(axis=1)]
        values = self._temporal_aggregator.aggregate_2d(new_data, axis=0)
        # self._temporal_aggregator.aggregate_2d(self.data, axis=0, ignore_nan=self.ignore_nan)
        return values

    def to_dataframe(self):
        """ Return a `pandas.DataFrame` of the recorder data
        This DataFrame contains a MultiIndex for the columns with the recorder name
        as the first level and scenario combination names as the second level. This
        allows for easy combination with multiple recorder's DataFrames
        """
        index = self.model.timestepper.datetime_index
        sc_index = self.model.scenarios.multiindex

        return pandas.DataFrame(
            data=np.array(self.data), index=index, columns=sc_index)

    @classmethod
    def load(cls, model, data):
        nodes = [model._get_node_from_ref(model, n) for n in data.pop('nodes')]
        return cls(model, nodes, **data)


RelativeCropYieldRecorder.register()

# The next classes could be used to the evaluation of model performance and calibration.
# see pywr.recordes.calibration

class AbstractComparisonNodeRecorder(NumpyArrayNodeRecorder):
    """ Base class for all Recorders performing timeseries comparison of `Node` flows
    """

    def __init__(self, model, node, observed, obs_freq=None, **kwargs):
        super(AbstractComparisonNodeRecorder, self).__init__(model, node, **kwargs)

        self.observed = observed
        self._aligned_observed = None
        self.obs_freq = obs_freq

    def setup(self):
        super(AbstractComparisonNodeRecorder, self).setup()
        # Align the observed data to the model

        from pywr.parameters import align_and_resample_dataframe
#        self._aligned_observed = align_and_resample_dataframe(self.observed, self.model.timestepper.datetime_index)

        freq = self.obs_freq
        index_col = self.observed.index.tolist()
        start, end = index_col[0], index_col[-1]
        timestepper = pandas.period_range(start=start, end=end, freq=freq)
        self._aligned_observed = align_and_resample_dataframe(
            self.observed, timestepper, 'mean')

    @classmethod
    def load(cls, model, data):
        # called when the parameter is loaded from a JSON document

        observed = data.pop("observed")
        index_col = data.pop("index_col")
        url = data.pop("url")
        obs_freq = data.pop("obs_freq")

        data_observed = pandas.read_excel(url)

        observed = pandas.DataFrame(
            data=np.array(data_observed[observed]), 
            index=data_observed[index_col])

        node = model._get_node_from_ref(model, data.pop("node"))

        return cls(model, node, observed, obs_freq, **data)


class RootMeanSquaredErrorNodeRecorder(AbstractComparisonNodeRecorder):
    """ Recorder evaluates the RMSE between model and observed """
    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed
        mod = self.data

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(
                self.data, 
                index=self.model.timestepper.datetime_index).resample(freq).mean()

        new = pandas.merge(
            obs, mod, how='inner', left_index=True, right_index=True)
        obs = new.iloc[:, 0].to_frame().T.reset_index(drop=True).T
        mod = new.iloc[:, 1].to_frame().T.reset_index(drop=True).T

        val = np.sqrt(np.mean((obs - mod) ** 2, axis=0))

        return val.values


RootMeanSquaredErrorNodeRecorder.register()


class NashSutcliffeEfficiencyNodeRecorder(AbstractComparisonNodeRecorder):
    """ Recorder evaluates the Nash-Sutcliffe efficiency model and observed """
    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed

        mod = self.data

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(
                self.data, 
                index=self.model.timestepper.datetime_index).resample(freq).mean()

        new = pandas.merge(
            obs, mod, how='inner', left_index=True, right_index=True)
        obs = new.iloc[:, 0].to_frame().T.reset_index(drop=True).T
        mod = new.iloc[:, 1].to_frame().T.reset_index(drop=True).T

        obs_mean = np.mean(obs, axis=0)

        val = 1.0 - np.sum((obs-mod)**2, axis=0)/np.sum((obs-obs_mean)**2, axis=0)

        return val.values


NashSutcliffeEfficiencyNodeRecorder.register()


class PercentBiasNodeRecorder(AbstractComparisonNodeRecorder):
    """ Recorder evaluates the percent bias between model and observed """
    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed
        mod = self.data

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(
                self.data, 
                index=self.model.timestepper.datetime_index).resample(freq).mean()

        new = pandas.merge(obs, mod, how='inner', left_index=True, right_index=True)
        obs = new.iloc[:, 0].to_frame().T.reset_index(drop=True).T
        mod = new.iloc[:, 1].to_frame().T.reset_index(drop=True).T

        val = np.sum(obs-mod, axis=0)*100/np.sum(obs, axis=0)

        return val.values


PercentBiasNodeRecorder.register()


class AbstractComparisonStorageRecorder(NumpyArrayStorageRecorder):
    """ Base class for all Recorders performing timeseries comparison of `Storage Node`
    """

    def __init__(self, model, node, observed, obs_freq=None, **kwargs):
        super(AbstractComparisonStorageRecorder, self).__init__(model, node, **kwargs)

        self.observed = observed
        self._aligned_observed = None
        self.obs_freq = obs_freq

    def setup(self):
        super(AbstractComparisonStorageRecorder, self).setup()
        # Align the observed data to the model

        from pywr.parameters import align_and_resample_dataframe
        #        self._aligned_observed = align_and_resample_dataframe(self.observed, self.model.timestepper.datetime_index)

        freq = self.obs_freq
        index_col = self.observed.index.tolist()
        start, end = index_col[0], index_col[-1]
        timestepper = pandas.period_range(start=start, end=end, freq=freq)
        self._aligned_observed = align_and_resample_dataframe(self.observed, timestepper, 'mean')

    @classmethod
    def load(cls, model, data):
        # called when the parameter is loaded from a JSON document

        observed = data.pop("observed")
        index_col = data.pop("index_col")
        url = data.pop("url")
        obs_freq = data.pop("obs_freq")

        data_observed = pandas.read_excel(url)

        observed = pandas.DataFrame(data=np.array(data_observed[observed]), index=data_observed[index_col])

        node = model._get_node_from_ref(model, data.pop("node"))

        return cls(model, node, observed, obs_freq, **data)


class NashSutcliffeEfficiencyStorageRecorder(AbstractComparisonStorageRecorder):
    """ Recorder evaluates the Nash-Sutcliffe efficiency model and observed """

    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed

        mod = self.data

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(self.data, index=self.model.timestepper.datetime_index).resample(freq).mean()

        new = pandas.merge(obs, mod, how='inner', left_index=True, right_index=True)
        obs = new.iloc[:, 0].to_frame().T.reset_index(drop=True).T
        mod = new.iloc[:, 1].to_frame().T.reset_index(drop=True).T

        obs_mean = np.mean(obs, axis=0)

        val = 1.0 - np.sum((obs - mod) ** 2, axis=0) / np.sum((obs - obs_mean) ** 2, axis=0)

        return val.values


NashSutcliffeEfficiencyStorageRecorder.register()


# Ecological metrics to quantify Ecological Risk due to Flow Alteration (ERFA)
# Implementation based on Laize et al. 2014
# Projected Flow Alteration and Ecological Risk For Pan‐European Rivers

# Indicators of Hydrological Alteration (IHA)

class MonthsOverHighThresholdNodeRecorder(AbstractComparisonNodeRecorder):
    """ Recorder to calculate the number of months above high flow threshold
    (derived from baseline) for each simulation year

    --> Hydrological metric H1 used for MFRI 1 and 2
    """

    def __init__(self, *args, **kwargs):
        self.high_threshold = kwargs.pop('high_threshold_%')
        super().__init__(*args, **kwargs)

    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed

        threshold = obs.apply(np.percentile, q=self.high_threshold)

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(self.data, index=self.model.timestepper.datetime_index).resample(freq).sum()

        mode = mod.ge(threshold).resample('Y').sum()
        obse = obs.ge(threshold).resample('Y').sum()

        values = pandas.concat([mode, obse], axis=1).mul(1)
        columns = ['Simulated', 'Observed']
        values.columns = columns

        return values


MonthsOverHighThresholdNodeRecorder.register()


class MonthsMaxFlowNodeRecorder(AbstractComparisonNodeRecorder):
    """Recorder to calculate the Month (1-12) when max flow occurs for each year

    --> Hydrological metric H2 used for MFRI 3
    """

    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(self.data, index=self.model.timestepper.datetime_index).resample(freq).sum()

        columns = ['Simulated', 'Observed']
        values = pandas.concat([mod, obs], axis=1)
        values.columns = columns
        values = values.resample('Y').agg({'Simulated': 'idxmax', 'Observed': 'idxmax'})

        for i in columns:
            values[i] = values[i].apply(lambda x: x.strftime('%Y-%m'))
            values[i] = values[i].str[-2:]
            values[i] = values[i].astype('float')

        return values


MonthsMaxFlowNodeRecorder.register()


class SeasonalFlowsNodeRecorder(AbstractComparisonNodeRecorder):
    """Flow in specifics months for each year

    --> Hydrological metrics H3 to H6 used for MFRI 4 to 11
    """

    def __init__(self, *args, **kwargs):
        self.months = kwargs.pop('months')
        super().__init__(*args, **kwargs)

    def values(self):

        freq = self.obs_freq
        months = self.months
        obs = self._aligned_observed

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(
                self.data, 
                index=self.model.timestepper.datetime_index).resample(freq).sum()

        import calendar

        month_number = []

        for i in months:
            month_number.append(list(calendar.month_abbr).index(i))

        inx = mod.index

        dfs_obs = []
        dfs_mod = []

        for i in month_number:
            tem_mod = mod.loc[inx.month == i]
            tem_mod = tem_mod.resample('Y').mean()

            tem_obs = obs.loc[inx.month == i]
            tem_obs = tem_obs.resample('Y').mean()

            dfs_mod.append(tem_mod)
            dfs_obs.append(tem_obs)

        mod = pandas.concat(dfs_mod, axis=1)
        obs = pandas.concat(dfs_obs, axis=1)

        mod.columns = months
        obs.columns = months

        mod = mod.add_prefix('Simulated_')
        obs = obs.add_prefix('Observed_')

        values = pandas.concat([mod, obs], axis=1)

        df_values = []
        for i in self.months:
            tem_cols = []

            for cols in values.columns:
                if cols.endswith(i):
                    tem = cols
                    tem_cols.append(tem)

            tem2 = values.loc[:, tem_cols]
            tem2.columns = ['Simulated', 'Observed']
            df_values.append(tem2)

        return df_values


SeasonalFlowsNodeRecorder.register()


class MonthsBelowLowThresholdNodeRecorder(AbstractComparisonNodeRecorder):
    """ Recorder to calculate the number of months below low flow threshold
    (derived from baseline) for each simulation year

    --> Hydrological metrics H7 used for MFRI 12 and 13
    """

    def __init__(self, *args, **kwargs):
        self.low_threshold = kwargs.pop('low_threshold_%')
        super().__init__(*args, **kwargs)

    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed

        threshold = obs.apply(np.percentile, q=self.low_threshold)

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(
                self.data, 
                index=self.model.timestepper.datetime_index).resample(freq).sum()

        mode = mod.le(threshold).resample('Y').sum()
        obse = obs.le(threshold).resample('Y').sum()

        values = pandas.concat([mode, obse], axis=1).mul(1)
        columns = ['Simulated', 'Observed']
        values.columns = columns

        return values


MonthsBelowLowThresholdNodeRecorder.register()


class MonthsMinFlowNodeRecorder(AbstractComparisonNodeRecorder):
    """Recorder to calculate the Month (1-12) when min flow occurs for each year

    --> Hydrological metrics H8 used for MFRI 14
    """

    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(
                self.data, 
                index=self.model.timestepper.datetime_index).resample(freq).sum()

        columns = ['Simulated', 'Observed']
        values = pandas.concat([mod, obs], axis=1)
        values.columns = columns
        values = values.resample('Y').agg({'Simulated': 'idxmin', 'Observed': 'idxmin'})

        for i in columns:
            values[i] = values[i].apply(lambda x: x.strftime('%Y-%m'))
            values[i] = values[i].str[-2:]
            values[i] = values[i].astype('float')

        return values


MonthsMinFlowNodeRecorder.register()


class LowFlowSequencesNodeRecorder(AbstractComparisonNodeRecorder):
    """Number of low flow sequences (i.e. at least 2 consecutive months below under low flow threshold)

    --> Hydrological metrics H9 used for MFRI 15 and 16
    """

    def __init__(self, *args, **kwargs):
        self.low_threshold = kwargs.pop('low_threshold_%')
        super().__init__(*args, **kwargs)

    def values(self):

        freq = self.obs_freq
        obs = self._aligned_observed

        threshold = obs.apply(np.percentile, q=self.low_threshold)

        if freq is None:
            mod = self.data
        else:
            mod = pandas.DataFrame(self.data, index=self.model.timestepper.datetime_index).resample(freq).sum()

        # TODO give a look to the class because at the moment it considers a multi-year sequence as
        # only one value and this value is assigned to the year where the low flows start.

        mode = mod.le(threshold).mul(1)
        mode.columns = ['Simulated']

        mode['Cumulative'] = mode.Simulated.eq(0).cumsum()
        mode['_Simulated'] = mode.groupby('Cumulative').Simulated.transform('cumsum').ge(2)
        mode['_Simulated'] = \
            mode['_Simulated'].loc[mode['_Simulated'] != mode['_Simulated'].shift()]

        mod = mode['_Simulated'].resample('Y').sum()

        obse = obs.le(threshold).mul(1)
        obse.columns = ['Observed']

        obse['Cumulative'] = obse.Observed.eq(0).cumsum()
        obse['_Observed'] = obse.groupby('Cumulative').Observed.transform('cumsum').ge(2)
        obse['_Observed'] = \
            obse['_Observed'].loc[obse['_Observed'] != obse['_Observed'].shift()]

        obs = obse['_Observed'].resample('Y').sum()

        values = pandas.concat([mod, obs], axis=1)
        values.columns = ['Simulated', 'Observed']

        return values


LowFlowSequencesNodeRecorder.register()


class EcologicalRiskFlowAlterationNodeRecorder(AbstractComparisonNodeRecorder):
    """ Difference between Monthly Flow Regime Indicators (MFRIs)
    """

    def __init__(self, *args, **kwargs):
        self.high_threshold = kwargs.pop('high_threshold_%')
        self.low_threshold = kwargs.pop('low_threshold_%')
        self.months = kwargs.pop('months')
        super().__init__(*args, **kwargs)

    def MFRI_median(self, metrics):
        return metrics.apply(np.percentile, q=50)

    def MFRI_iqr(self, metrics):
        return metrics.apply(np.percentile, q=75) - metrics.apply(np.percentile, q=25)

    def MFRI_mode(self, metrics):
        return metrics.mode().iloc[0]

    # Difference between Monthly Flow Regime Indicators (MFRIs) if median or IQR
    def Dif_MFRI_med_iqr(self, Series):
        if Series['Observed'] == 0:
            if Series['Simulated'] == 0:
                dif = 0
            else:
                dif = 999
        else:
            dif = abs(Series['Observed'] - Series['Simulated']) / Series['Observed']

        return dif

    def Dif_MFRI_mode(self, Series):
        dif = abs(Series['Observed'] - Series['Simulated'])
        return dif

    # Ecological Risk Flow Alteration ERFA code
    def erfa_code(self, bool_dif, breaks):
        num_dif = sum(bool_dif)

        if num_dif == 0:
            code = 0
        else:
            if num_dif <= breaks[0]:
                code = 1
            else:
                if num_dif <= breaks[1]:
                    code = 2
                else:
                    code = 3
        return code

    def values(self):

        # H1 to MFRI 1 and 2
        metrics_H1 = MonthsOverHighThresholdNodeRecorder.values(self)
        Series_mfri1 = self.MFRI_median(metrics_H1)
        Series_mfri2 = self.MFRI_iqr(metrics_H1)

        # H2 to MFRI 3
        metrics_H2 = MonthsMaxFlowNodeRecorder.values(self)
        Series_mfri3 = self.MFRI_mode(metrics_H2)

        # H3-H6 to MFRI 4-11
        metrics_H3_H6 = SeasonalFlowsNodeRecorder.values(self)
        Series_mfri4 = self.MFRI_median(metrics_H3_H6[0])
        Series_mfri5 = self.MFRI_iqr(metrics_H3_H6[0])
        Series_mfri6 = self.MFRI_median(metrics_H3_H6[1])
        Series_mfri7 = self.MFRI_iqr(metrics_H3_H6[1])
        Series_mfri8 = self.MFRI_median(metrics_H3_H6[2])
        Series_mfri9 = self.MFRI_iqr(metrics_H3_H6[2])
        Series_mfri10 = self.MFRI_median(metrics_H3_H6[3])
        Series_mfri11 = self.MFRI_iqr(metrics_H3_H6[3])

        # H7 to MFRI 12 and 13
        metrics_H7 = MonthsBelowLowThresholdNodeRecorder.values(self)
        Series_mfri12 = self.MFRI_median(metrics_H7)
        Series_mfri13 = self.MFRI_iqr(metrics_H7)

        # H8 to MFRI 14
        metrics_H8 = MonthsMinFlowNodeRecorder.values(self)
        Series_mfri14 = self.MFRI_mode(metrics_H8)

        # H9 to MFRI 15 and 16
        metrics_H9 = LowFlowSequencesNodeRecorder.values(self)
        Series_mfri15 = self.MFRI_median(metrics_H9)
        Series_mfri16 = self.MFRI_iqr(metrics_H9)

        # Abosolute difference
        # TODO try to do this in a smart way
        abs_dif_mfri1 = self.Dif_MFRI_med_iqr(Series_mfri1)
        abs_dif_mfri2 = self.Dif_MFRI_med_iqr(Series_mfri2)
        abs_dif_mfri3 = self.Dif_MFRI_mode(Series_mfri3)
        abs_dif_mfri4 = self.Dif_MFRI_med_iqr(Series_mfri4)
        abs_dif_mfri5 = self.Dif_MFRI_med_iqr(Series_mfri5)
        abs_dif_mfri6 = self.Dif_MFRI_med_iqr(Series_mfri6)
        abs_dif_mfri7 = self.Dif_MFRI_med_iqr(Series_mfri7)
        abs_dif_mfri8 = self.Dif_MFRI_med_iqr(Series_mfri8)
        abs_dif_mfri9 = self.Dif_MFRI_med_iqr(Series_mfri9)
        abs_dif_mfri10 = self.Dif_MFRI_med_iqr(Series_mfri10)
        abs_dif_mfri11 = self.Dif_MFRI_med_iqr(Series_mfri11)
        abs_dif_mfri12 = self.Dif_MFRI_med_iqr(Series_mfri12)
        abs_dif_mfri13 = self.Dif_MFRI_med_iqr(Series_mfri13)
        abs_dif_mfri14 = self.Dif_MFRI_mode(Series_mfri14)
        abs_dif_mfri15 = self.Dif_MFRI_med_iqr(Series_mfri15)
        abs_dif_mfri16 = self.Dif_MFRI_med_iqr(Series_mfri16)

        med_iqr_t = 0.3
        mode_t = 1

        bool_dif = [np.greater(abs_dif_mfri1, med_iqr_t), np.greater(abs_dif_mfri2, med_iqr_t),
                    np.greater(abs_dif_mfri3, mode_t), np.greater(abs_dif_mfri4, med_iqr_t),
                    np.greater(abs_dif_mfri5, med_iqr_t), np.greater(abs_dif_mfri6, med_iqr_t),
                    np.greater(abs_dif_mfri7, med_iqr_t), np.greater(abs_dif_mfri8, med_iqr_t),
                    np.greater(abs_dif_mfri9, med_iqr_t), np.greater(abs_dif_mfri10, med_iqr_t),
                    np.greater(abs_dif_mfri11, med_iqr_t), np.greater(abs_dif_mfri12, med_iqr_t),
                    np.greater(abs_dif_mfri13, med_iqr_t), np.greater(abs_dif_mfri14, mode_t),
                    np.greater(abs_dif_mfri15, med_iqr_t), np.greater(abs_dif_mfri16, med_iqr_t)]

        ERFA_class_breaks = [5, 10]

        print(bool_dif)

        ERFA = self.erfa_code(bool_dif, ERFA_class_breaks)

        return ERFA


EcologicalRiskFlowAlterationNodeRecorder.register()

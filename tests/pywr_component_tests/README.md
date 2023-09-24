# Tests for irrigation and potable water abstractions

## List of tests
- River split into two separate branches: `test_river_split.py`
- Custom irrigation water demand: `test_custom_irrigation.py` 
- Abstractions from reservoirs: `test_reservoir_abstraction.py`
- Abstractions from river streams: `test_river_abstraction.py`
- Abstractions from river with upstream storage: `test_river_reservoir_abstraction.py`
- Abstractions from agricultural reservoir equipped with Ogee overflow: `test_agri_reservoir_abstraction.py`
- Abstractions from agricultural reservoir with water release governed by a flow-volume relationship (curve), similarly to HP reservoirs: `test_agri_reservoir_abstraction_control_curve.py`

To run all tests execute:
```bash
python run_tests.py
```
Alternatively, to run individual tests:
```bash
pytest [python_filename]
```

### River split
Tests a river split structure that splits the flow in proportion to one another into several downstream legs.
```mermaid
graph TD;
    Upstream-->Split
    Split-->Left_Node
    Split-->Right_Node
```
The split is implemented with Pywr's `riversplit` node.
```json
    {   "name": "Split",
        "type": "riversplit",
        "factors": [0.1, 0.4],
        "slot_names": ["left", "right"]
    }
```

### Custom irrigation water demand
Irrigation demand is determined using a custom `IrrigationWaterRequirementParameter` which calculates the amount of water that is required to support vegetation at different growth stages from sowing to harvesting. The water requirements are evaluated for each month using a 12x1 array of crop coefficients `Kc`. These crop coefficients are determined and unique for each irrigation scheme and represent averaged values determined for each irrigation scheme based on its crop calendar and mixture of crops. `IrrigationWaterRequirementParameter` additionally calculates the yield and value of harvested crops as a function of crop parameters. The yield (and subsequently also price) of harvested crops is reduced proportionally to water deficits occuring during the simulation period. 

An example JSON formulation of `IrrigationWaterRequirementParameter` is shown below.

```json
    "Crops_1": {
        "type": "IrrigationWaterRequirement",
        "area": 46.95,
        "reference_et": 1.0,
        "crop_composition": {
            "1": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1},
            "2": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1},
            "3": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1},
            "4": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1},
            "5": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1},
            "6": {"MONSOON_RICE": 0.68,"SESAME": 0.16,"MAIZE": 0.16},
            "7": {"MONSOON_RICE": 0.68,"SESAME": 0.16,"MAIZE": 0.16},
            "8": {"MONSOON_RICE": 0.68,"SESAME": 0.16,"MAIZE": 0.16},
            "9": {"MONSOON_RICE": 0.68,"SESAME": 0.16,"MAIZE": 0.16},
            "10": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1},
            "11": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1},
            "12": {"SUMMER_RICE": 0.72,"SMALL_VEG": 0.18,"SOYBEAN": 0.1}
        },
        "crop_db_url": "crop_parameters.json",
        "rainfall_parameter": "__Irrigation__:rain_mm",
        "et_parameter": "__Irrigation__:evaporation_mm",
        "crop_water_factor_parameter": {
            "type": "monthlyprofile",
            "values": [0.4,0.4,0.4,0.4,1.25,1.25,1.25,1.25,0.75,0.75,0.75,0.75]
        }
    },
```
The parameter requires a composition of crops (attribute `"crop_composition"`) in each month and parameters of each crop (attribute `"crop_db_url"`) to calculate the overall yield and crop revenue that are then recorder in a custom `RelativeCropYieldRecorder`. 

An example JSON file entry for a `RelativeCropYieldRecorder` is shown below.
```json
    "Total_Yield": {
        "type": "RelativeCropYieldRecorder",
        "crop_cultivation_steps": 16,
        "nodes": [
            "Irrigation_1",
            "Irrigation_2",
            "Irrigation_3"
        ],
        "temporal_agg_func": "sum",
        "is_objective": null
    }
```
Crop recorder calculates the overall yield in each month based on the crop composition provide in `IrrigationWaterRequirementParameter`. Currently, the recorder requires an additional parameter `"crop_cultivation_steps"` that quantifies the amount of time-steps between sowing and harvesting stages of the crop cultivation. This is NOT GENERIC and needs improvement but satisfies the requirements of modelling the Burmese river basins since the crop calendars suggest that all crops considered in the model are cultivated for the period of 4 months. Hence, `crop_cultivation_steps = 16` given that the simulation time step is 7 days, i.e. one week and therefore there 4 months contain 4 * 4 = 16 time steps.

### Abstractions from multipurpose reservoirs
Reservoir abstraction is configured with an intermediate `Abstraction` node in which `max_flow` is equal to the fraction (0-1) of `max_flow` of the demand node. The node configuration is shown below.
```mermaid
graph LR;
    Reservoir_1-->Abstraction-->Demand
    Demand-.->Return
    Return-->Downstream
    Reservoir_1-- SPILL --> Downstream
```
The fraction of demand that can be supplied by the reservoir is modelled with Pywr's `ControlCurveInterpolatedParameter`, e.g. 
```json
    "Reservoir_Abstraction_Restriction": {
        "storage_node": "Reservoir_1",
        "control_curves": [0.50, 0.30],
        "values": [1.0, 1.0, 0.7, 0.0],
        "type": "ControlCurveInterpolatedParameter"
    },
```
In the example, abstraction is equalt to 100\% of demand between fill volume fractions in `Reservoir_1` between 1.0 and 0.5. Afterwards, the demand restriction increases linearly from 0 to 0.3 (demand fraction decreases from 1.0 to 0.7) if reservoir fraction falls between 50\% and 30\%. For reservoir volume fractions below 30\% the abstraction restriction goes from 30\% up to 100\% in the extreme case when reservoir becomes empty.

Abstraction node `max_flow` attribute is set using `AggregatedParameter` that multiplies the demand by the demand restriction.
```json
    "Abstraction_Flow": {
        "type": "aggregated",
        "agg_func": "product",
        "parameters": [
            "Demand",
            "Reservoir_Abstraction_Restriction"
        ]}
```

Some of the abstracted water returns back to the river downstream. In agricultural demand applications we assume across all Burmese river basin models that 20\% of the abstracted water is returned whilst the remaining 80\% is consumed for crop growth and evapotranspiration from vegetation as well as irrigation infrastructure. In potable water abstraction we assume this ratio to be 60\%, i.e. that 60\% of abstracted water for domestic use returns back to the river as treated/untreaded wastewater.
Return flow is modelled using an `input` node which flow is set to be a constant fraction of abstraction volume using `AggregatedNode`, i.e.
```json
    {
        "name": "ReturnProportion",
        "type": "aggregatednode",
        "nodes": ["Demand", "Return"],
        "factors": [1, 0.2]
    }
```

### Abstractions from river streams
```mermaid
graph LR;
    River_split-->River_Gauge-->Merge
    River_split-->Abstraction-->Demand
    Demand-.->Return
    Return-->Merge
```

Abstraction from rivers is controlled as a function of flow in the river gauge positioned immediately below the abstraction point (split). In the Burmese models the flow signal is measured as a rolling mean (moving average) across previous three timesteps and implemented with Pywr's `RollingMeanFlowNodeRecorder`

```json
    "__Rivergauge__:rolling_mean":{
    "type": "RollingMeanFlowNodeRecorder",
    "node": "Rivergauge",
    "timesteps": 3}
```

If the observed flow signal coming from the rolling mean flow recorder is below a set threshold, the abstraction volume is set to zero. Otherwise, the model tries to abstract the full amount of water required. The threshold is set as a proportion (usually greater than 1) of a minimum residual flow (MRF) at the location of the river split/river gauge. Abstraction restriction is implemented using the `RecorderThreshold` parameter.

```json
    "Abstraction_Restriction": {
        "type": "RecorderThreshold",
        "recorder": "__Rivergauge__:rolling_mean",
        "threshold": 2,
        "predicate": "GT",
        "values":[0,1]}
```

### Abstractions from river streams directly and via upstream storage

Abstraction with upstream water storage is set up as follows:
* Water is abstracted from the `River_split` node and split into two paths: the irrigation demand node and the reservoir.
* The abstraction flow is zero if the rolling mean of the flow in the rivergauge node falls below the threshold. 
* Direct abstraction from river has a higher priority than abstraction via reservoir, i.e. irrigation demand is satisfied first using the water taken up directly from the river stream and if this is not possible, e.g. because it would violate the Minimum Environmental Flow downstream, then the water is taken up from the reservoir. 
* Spill from the reservoir (storage) is directed back to the `River_Gauge` node.

The proportions of costs are as follows: `Demand` **<-6>**, `River_Abstraction` **<-4>**, `Storage` **<-3>**, `Spill` **<+1>**. In this way, agricultural demand is first satisfied via river abstraction (total cost of -10). If the demand cannot be satisfied via river abstraction, the demand is satisfied from reservoir. Water tends to pass through the reservoir, either to satisfy the agricultural demand (total cost of -9) or overflows the reservoir and comes back to the `River_Gauge` node via spill node (total cost of -2). River abstraction and Reservoir abstraction share the same rule, i.e. are based on the flow conditions in the `River_Gauge`.

```mermaid
graph LR;
    River_split-->River_Gauge-->Merge
    River_split-->River_Abstraction-->Demand
    River_split-->Reservoir_Abstraction-->Storage-->Demand
    Storage-->Spill-->River_Gauge
    Demand-.->Return
    Return-->Merge
```

### Abstractions from irrigation reservoirs equipped with overflows

Abstractions from irrigation reservoirs equipped with overflows resembles abstractions from river sections. As in the case of abstractions from rivers, demand restrictions are a function of the flow regime in the downstream `RiverGauge` node. 
```mermaid
graph LR;
    Reservoir_1-->Abstraction-->Demand
    Demand-.->Return
    Return-->Downstream
    Reservoir_1-- OVERFLOW --> River_Gauge--> Downstream
    Reservoir_1-- SPILL --> River_Gauge
```
The difference between abstractions from irrigation reservoirs and from river sections is in the nature of the flow regime coming out of the upstream (reservoir) node vs the river split node. Whilst in the latter, the flow is *natural*, in the case of the former, the flow follows the dynamics created by the overflow in which the flow rate is dependent on the height of the water above the overflow weir. In other words, the reservoirs equipped with overflows allow for additional retention due to dynamically varying water level above the weir. The weir can be fixed-height or variable-height in order to utilize more reservoir volume for flow balancing. The reservoir is additionally equipped with a spill that releases additional volumes of water that cannot pass trough the weir.

The flow *release* via the overflow is modelled with a custom parameter. In our case, Ogee type spillway is implemented in the custom `OgeeSpillwayParameter` but other spillways can be implemented as well.

```json
    "__Overflow_discharge__":{
        "type": "OgeeSpillwayParameter",
        "crest_length": 10,
        "crest_level": {
            "type": "monthlyprofile",
            "values": [233, 232, 231, 229, 228, 227, 228, 229, 230, 231, 232, 233]
        },
        "des_head": 5,
        "water_elev_parameter": "__Reservoir__:level"
    }
```

The parameter in the above example calculates the flow from Ogee spillway with crest length of 10 metres and a crest level varying monthly accordingly to a fixed monthly profile. A default discharge coefficient of `2.2` is implemented but a different coefficient can be added in `dis_coeff`. The design head is the design level of water above the weir. It is used to scale the discharge coeffient from the nominal value as a function of water level above the weir. Water elevation in the reservoir is obtained from `__Reservoir__:level` below:
```json
"__Reservoir__:level": {
    "type": "interpolatedvolume",
    "node": "Reservoir_2",
    "volumes": [  0.0, 355.0, 712.5, 852.5, 1010.0, 1280.0, 1490.0, 2140.0, 2320.0],
    "values":  [209.0, 226.0, 229.5, 230.5,  231.5,  233.0,  234.0,  236.5,  237.4],
    "kind": "cubic"
    }
```

### Abstractions from irrigation reservoirs operated using flow-volume release rules

It may be difficult to adjust the Ogee overflow parameters such that the operation of the reservoir under varying conditions, e.g. climate change perturbed inputs, is adaptive and maximizes the availability of water for irrigation whilst satisfying the environmental flow constraints. In such cases, the water release from reservoirs can be modelled using a volume-flow release curve, similiarly to what is often applied in the operation of hydroelectric reservoirs. The water abstraction configuration is the same like in case of reservoirs equipped with overflows, but the overflow discharge is modelled with Pywr's `ControlCurveInterpolatedParameter` parameter instead, e.g.
```json
"__Reservoir3_discharge__":{
            "type": "ControlCurveInterpolatedParameter",
            "storage_node": "Reservoir3",
            "control_curves": [0.41, 0.25, 0.25, 0.00, 0, 0],
            "values":         [2.34, 7.94, 7.94, 0.00, 0.00, 0, 0, 0]
        },
```

# Tests for irrigation and potable water abstractions

## List of tests
- River split into two separate branches: `test_river_split.py`
- Custom irrigation water demand: `test_custom_irrigation.py` 
- Abstractions from reservoirs: `test_reservoir_abstraction.py`
- Abstractions from river streams: `test_river_abstraction.py`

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
Crop recorder calculates the overall yield in each month based on the crop composition provide in `IrrigationWaterRequirementParameter`. Currently, the recorder requires an additional parameter `"crop_cultivation_steps"` that quantifies the amount of time-steps between sowing and harvesting stages of the crop cultivation. This is NOT GENERIC and needs improvement but satisfies the requirements of modelling the Burmese river basins since the crop calendars suggest that all crops considered in the model are cultivated for the period of 4 months. Hence, `crop_cultivation_steps = 16` given that the simulation time step is 7 days.

### Abstractions from reservoirs
Reservoir abstraction is configured with an intermediate `Abstraction` node in which `max_flow` is equal to the fraction (0-1) of `max_flow` of the demand node. The node configuration is shown below.
```mermaid
graph LR;
    Reservoir_1-->Abstraction-->Demand
    Demand-.->Return
    Return-->Downstream
    Reservoir_1--> Downstream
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
            ]
        }
```

Some of the abstracted water returns back to the river downstream. In agricultural demand applications we assume across all Burmese river basin models that 20\% of the abstracted water is returned whilst the remaining 80\% is consumed for crop growth and evapotranspiration from vegetation as well as irrigation infrastructure. In potable water abstraction we assume this ratio to be 60\%, i.e. that 60\% of abstracted water for domestic use returns back to the river as treated/untreaded wastewater.
Return flow is modelled using an `input` node which flow is set to be a constant fraction of abstraction volume using `AggregatedNode`, i.e.
```json
        {
            "name": "ReturnProportion",
            "type": "aggregatednode",
            "nodes": ["Demand", "Return"],
            "factors": [1, 0.2]
        },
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
	    "timesteps": 3
	}
```

If the observed flow signal coming from the rolling mean flow recorder is below a set threshold, the abstraction volume is set to zero. Otherwise, the model tries to abstract the full amount of water required. The threshold is set as a proportion (usually greater than 1) of a minimum residual flow (MRF) at the location of the river split/river gauge. Abstraction restriction is implemented using the `RecorderThreshold` parameter.

```json
        "Abstraction_Restriction": {
        	"type": "RecorderThreshold",
        	"recorder": "__Rivergauge__:rolling_mean",
        	"threshold": 2,
        	"predicate": "GT",
        	"values":[0,1]
        }
```


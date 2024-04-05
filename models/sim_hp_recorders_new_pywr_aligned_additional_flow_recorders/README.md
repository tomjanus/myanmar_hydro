# Calibrated models modified manually to match the HP production figures accordingly to IFC

**NOTE:** During calibration, the model required modification of input flows.
The modification configuration file with multiplication factors (`factor`) and base flow offset (`base`) is given in `flow_mod.json` configuration file.

These models are 'aligned' to approximate HP generation estimates provided in the IFC database of dams in Myanmar.
The alignment was done for historical flows only and required modification of input .h5 files as well.

These model versions introduce additional flow recorders on turbines and abstraction points for irrigation such that we can estimate fractions of water (synonymous with reservoir use) allocated to irrigation and hydroelectric energy production. We assume that multipurpose reservoirs featured in our water resources models are bi-purpose, i.e. hydroelectric and irrigation only. We assume that potable water use is insignificanlty small compared to agricultural and hydroelectric water usages and can be omitted from analysis without much loss of accuracy.

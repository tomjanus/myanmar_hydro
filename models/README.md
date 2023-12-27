# Collection of PyWr models for all major river basins in Myanmar
* Irrawaddy: Contains Irrawaddy and Chindwin river basins
* Salween: Contains Salween river basin
* Sittaung: Contains Sittaung, Mekong, Rakhine and Tanintharyi river basins

## Folders:
* sim_hp_recorders: Model versions with hydropower recorders only.
* sim_hp_recorders_new_pywr: Same as above but files modified to work with the newest version of pywr.
* sim_hp_irr_recorders: Model versions with hydropower recorders plus irrigation water demand and irrigation water deficit recorders.
* sim_hp_irr_recorders_new_pywr: Same as above but files modified to work with the newest version of pywr.
* sim_hp_recorders_new_pywr_aligned: Same as sim_hp_recorders but with modified parameters to match the HP production from IFC data.


# Model information
## Timestep
Timestep of one week ("1W") was chosen as a result of a comparison study performed on all three models in which the reservoir volumes and release rates were compared in model reservoirs at three differnet timesteps: daily, weekly and monthly.
For the time-step of 1M the water releases led to occasional emptying and overfilling of smaller reservoir present in the catchment as their hydraulic residence time (HRT) was smaller or on a similar time-scale to the time-step. A weekly timestep led to a significantly better performance whilst a 1D timestep did not offer much improvement. Hence, a weekly timestep was chosen to provide a good balance between model accuracy and the speed of execution.

## Units
Flows: Mm3/day
Volumes: Mm3
Areas: km2 == 10^6 * m2
Evaporation/Rain: mm/d
Height: m
Power: MWh/day


## Modelling conventions
It is assumed that RoR reservoirs have a negligble surface area and therefore, the effects of evaporation and rainfall on the water balance in those reservoirs, is also negligible. For this reason, the areas in all RoR hydropower have been set to zero to e.g. avoid run-time errors manifested as `non-feasible` solutions in the linear water allocation programme in case the amount of inflow to the reservoir < (inflow + rainfall).

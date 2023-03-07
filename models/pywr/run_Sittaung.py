from pywr.core import Model
from myanmar_hydro.custom_pywr_code.parameters import IrrigationWaterRequirementParameter

run_single = True
run_multi = False
run_base = False

if run_base:
    print('Running base')
    model = Model.load('Sittaung/Sittaung_pywr_base.json')
    model.run()

if run_single:
    print('Running historical with new Kc values')
    model = Model.load('Sittaung/Sittaung_pywr_historical_southampton_new_Kc.json')
    model.run()

if run_multi:
    print('Running multi climate with new Kc values')
    model = Model.load('Sittaung/Sittaung_pywr_climate_southampton_new_Kc.json')
    model.run()

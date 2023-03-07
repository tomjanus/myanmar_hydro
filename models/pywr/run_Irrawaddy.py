from pywr.core import Model
from myanmar_hydro.custom_pywr_code.parameters import IrrigationWaterRequirementParameter
run_single = True
run_multi = False
run_base = False
run_hms = False

if run_base:
    print('Running base')
    model = Model.load('Irrawaddy/Irrawaddy_pywr_base.json')
    model.run()

if run_single:
    print('Running historical with new Kc values')
    model = Model.load('Irrawaddy/Irrawaddy_pywr_historical_southampton_new_Kc.json')
    result = model.run()
    # combine recorder outputs to a single dataframe
    df = model.to_dataframe()
    df.to_excel("historical_Irrawaddy_sithu_output.xlsx")
    if run_hms:
        print('Running historical with HMS flows')
        model = Model.load('Irrawaddy/Irrawaddy_pywr_historical_hms.json')
        model.run()

if run_multi:
    print('Running multi climate with new Kc values')
    model = Model.load('Irrawaddy/Irrawaddy_pywr_climate_southampton_new_Kc.json')
    model.run()
    print('Running multi climate with HMS flows')
    model = Model.load('Irrawaddy/Irrawaddy_pywr_climate_hms.json')
    model.run()

# Collection of files storing data about crops and irrigations

## Files:

- `crop_parameters.json`: Yield, Kc, Price and nutritional data data for various crops grown locally in Myanmar
- `cropping_patterns.json`: Area, and planting sequence for every season for different crop types given the surface area fractions occupied by each crop type.
- `pywr_irrigation_crop_composition.json`: A dicionary of model 'composite' irrigations and their compositions and total areas in [ha].
- `pywr_irrigation_Kc.json`: Vectors of 12 Kc values representive of the crop calendars of all irrigation schemes represented in Pywr irrigation schemes. Each irrigation scheme in the Pywr model can represent one or more actual irrigation schemes. 
- `pywr_model_irrigation.json`: Pywr irrigation schemes, basins (pywr models) each irrigation schemes belongs to, and lists of actual irrigation schemes they represent.

## Data sources
Crop yields - https://ourworldindata.org/crop-yields

## Units:
Crop yields are reported in tonnes/hectare

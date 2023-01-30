# Derivation of input data for custom agricultural parameters in Pywr

## Input data:
### 1. Database of Burmese irrigation schemes
Raw input data describing each individual irrigation scheme in Myanmar that
has been recorder from local sources is stored in a config file in
`config/crops/cropping_patterns.json`. Each irrigation scheme is described
with a surface area in [ha] and a cropping pattern that divides the agricultural management into seasons. Each season is described with the start month, duration and composition of crops. The composition is modelled by a list of two-element tuples storing, respectively, the area fractions and the names of crops grown in the irrigation scheme in a given season.

### 2. Database of irrigation demand nodes in the water resources model
Irrigation demands in the water resources models of Myanmar represent irrigation water demands required by one or more irrigation schemes. Information about the irrigation schemes included in the calculation of the total water demand in every irrigation demand node in the pywr models is included in the configuration file in `config/crops/pywr_model_irrigation.json`.

### 3. Database of crop types
Parameters of each crop type necessary to derive the water requirement for crop growth, crop yield and revenue are stored in the configuration file in `config/crops/crop_parameters.json`. The crop water requirements are modelled with three crop coefficients `Kc` in accordance to the method proposed in `FAO 32`. These three coefficients: `Kc_init`, `Kc_mid`, and `Kc_end` model the relative difference of evapotranspiration with crops vs. without during the initial growth, maturity and final growth stages of crop cultivation from sowing until harvest.

## Data processing and Outputs:
Raw data is modelled and processed using classes in `irr_data_model.py`.
The processing of data for the models describing Burmese water resources is carried out in `main.py` producing two output files: `config/crops/pywr_irrigation_Kc.json`and `config/crops/pywr_irrigation_crop_composition.json`. The files store information about **Kc** vectors and **crop compositions** respectively, for every irrigation scheme representation in Pywr. The above data is required to model irrigation water requirements and crop yields and revenues from crop cultivation in each irrigation scheme.
Data processing follows the following steps:
#### Calculation of Kc values
1. For each irrigation (sub) scheme in each pywr irrigation scheme, get the composition of crops in cultivation season.
2. Interpolate Kc values for each crop over all months in the cultivation season from three values `Kc_init`, `Kc_mid`, `Kc_end` characterising the crop's evapotranspiration characteristics.
3. Multiply the results of (2) by the area occupied by each crop
4. Add the area weighted Kc vectors for each crop in each season for all irrigation (sub)schemes in the pywr irrigation scheme and divide the result by the total area, i.e. sum of the areas of the (sub) schemes

#### Calculation of crop composition
1. For each irrigation (sub) scheme in each pywr irrigation scheme, get the composition of crops in cultivation season.
2. In each month, note down the crops and their respective areas and add them to a dictionary representing crops and their respective areas in each month in a Pywr irrigation scheme that is composed of one or more (sub)schemes.
3. Divide the areas by the total irrigated area to obtain fractions of area in the total irrigated area for each crop type in each month.

### UML Diagram
```mermaid
classDiagram
    class IrrigationScheme{
        +String name
        -Dict _data
        +area() Float
        +cropping_pattern() Dict
    }
    class Crop{
        +String crop_name
        +Float Kc_init
        +Float Kc_mid
        +Float Kc_end
        +Float Yield
        +Float Price
        +as_dict() Dict
    }
    class PywrIrrigation{
        +String name
        +String basin
        +List~IrrigationScheme~ schemes
        +areas() List~Float~
        +total_area() ~Float~
        +number_of_schemes() ~Integer~
        +exists(name: String) Bool
        -_add_makeup(composition, makeup, area, month)$ Dict
        -_create_weighted_Kc_vector(Kc_vec,no_months, area)$ List~Float~
        +calculate_Kc(crop_database: CropDB) List~Float~
        +calculate_crop_composition(self) Tuple ~Float, Dict~
    }
    class CropDB{
        -Dict ~str~:~Crop~ _data
        +from_file(path: String)$ CropDB
        +available_crops() List~String~
        +get_crop(name: String) Crop
    }
    class IrrigationSchemeDB{
        +List~IrrigationScheme~ data
        +from_file(path: String)$ IrrigationSchemeDB
        +schemes() List~String~
        +get_scheme(name: String) IrrigationScheme
    }
    class PywrIrrigations{
        +List~PywrIrrigation~
        +from_file(file: String, irr_db: IrrigationSchemeDB)$ PywrIrrigations
        +irrigation_names(basin: String) List~String~
        +get_irrigation(name: String) PywrIrrigation
        +create_Kc_file(file_name: Path, crop_db: CropDB)
        +create_crop_composision_file(file_name: Path)
    }
    CropDB o-- Crop: is made of
    CropDB <-- PywrIrrigation: uses
    IrrigationSchemeDB o-- IrrigationScheme: is made of
    PywrIrrigation o-- IrrigationScheme: contains
    PywrIrrigations o-- PywrIrrigation: contains
    PywrIrrigations --> IrrigationSchemeDB: can instantiate from
    PywrIrrigations --> CropDB: depends on
```

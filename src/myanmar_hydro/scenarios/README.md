# Simulation of dam development scenarios within Pywr and other (coupled) models
This module offers draft architecture for simulating asset investment scenarios within Pywr models and other models connected to it in integrated modelling settings. It was designed to fulfill the simulation and optimization requirements of the Myanmer water resources study. The study requires: (A) simulation of various pre-configured dam portfolios (dams being active and inactive during simulation) and (B) swiching dams on/off on the fly in between consecutive simulation runs.
The module provides the following features:
- Supports saving dam scenarios to `yaml` configuration files
- Supports loading dam scenarios from `yaml` configuration files
- Supports programmatic (on-the-fly) dam switching
- Allows retrieving node, parameter and recorder data for Pywr dams from within Dam databases instantiated from Pywr model descriptions.
- Keeps track of default parameters values and default states in between scenario updates
- Combines data from water resources models with the geospatial data

## Scenario File Creation
Uses information about dam types, development statuses (stages), sizes, etc. from IFC database of dams together with development specifications, e.g. "turn on only storage dams that are existing or under construction" to create a pre-set dam configurations (scenarios) that can later be applied to models and simulated.
### UML diagram of classes in `sc_file_creators.py`
#### Things left to do
- [ ] :pig: Refactor and integrate file creation into scenario setter classe to remove duplication. 
```mermaid
classDiagram
class SingleModelPywrScenarioData {
    +List~Dict~ data
    +String name
    +add_dam_and_status(dam_name, dam_status)
    +to_yaml(output_path)
}
class MultiModelPywrScenarioData {
    +Dict[String,SingleModelPywrScenario] data
    +String name
    +add_scenario(String, pywr_scenario)
    +to_yaml(output_path)
}
class PresetScenarioConfig {
    +String sc_name
    +List~str~ incl_types
    +List~str~ incl_statuses
}
class MultiBasinPywrScenarioFileCreator {
        +Dict dams_by_basin
        +Dict dam_data
        +is_data_consistent() bool
        -dams_from_list() Dict[str, List~str~]
        -dams_from_config() Dict[str, List~str~]
        +config_to_sc_file(file_name, PresetScenarioConfig)
        +batch_config_to_sc_files(List~PresetScenarioConfig~)
    }
MultiModelPywrScenarioData --o SingleModelPywrScenarioData: contains
MultiBasinPywrScenarioFileCreator ..> MultiModelPywrScenarioData : uses
MultiBasinPywrScenarioFileCreator ..> SingleModelPywrScenarioData : uses
MultiBasinPywrScenarioFileCreator ..> PresetScenarioConfig : uses
```

## Setting and running investment scenarios
Simulation of different investment scenarios is implemented through a facade/wrapper class that brings together the `Model` and `DamCollection` objects and runs the model with a scenario of choice. Pre-defined scenarios are applied to a model with `apply_scenario()` method. Storage of default asset properties and asset statuses is done via the `DamCollection` object. Asset statuses can also be changed dynamically on individual assets by calling `switch_on()` and `switch_off()` methods.
### UML diagram of classes in `inv_scenario.py` and `sc_model.py`
```mermaid
classDiagram
    class InvestmentScenario {
        +Dict[AssetName, ONOFFStatus] config
        from_file(file_name: pathlib.Path, key: optional)$ InvestmentScenario
        +text_to_status(txt_status: str)* ONOFFStatus
        +status_to_txt(status: ONOFFStatus)* str
        +assets() List~str~
        +to_yaml(file_path)
        +switch_on(asset_name) 
        +switch_off(asset_name)
    }
    class ScenarioModel {
        <<interface>>
        apply_scenario(scenario: InvestmentScenario)
        switch_on(asset_name)
        switch_off(asset_name)
        reset_to_default(default_config: Dict[DamName, ONOFFStatus])
        run(self)
    }
    class PywrHPScenarioModel {
        +pywr.core.Model: model
        +PywrDamCollection: master_data
        +String: name
        +apply_scenario(scenario: InvestmentScenario)
        +switch_on(asset_name)
        +switch_off(asset_name)
        +reset_to_default(default_config: Dict[DamName, ONOFFStatus])
        +run()
        +storage_nodes() List~pywr.nodes.Storage~
        +storagenode_names() List~str~:
        +reload_model(model_file)
        -_get_node(self, name: str)
        -_get_parameter(field_name, field_value, keyword, par_type)
        -_get_hp_recorder(elev_par_name)
        
    }
    class DamSelectionScenarioModel {

    }
    ScenarioModel --> InvestmentScenario : depends on
    PywrHPScenarioModel ..|> ScenarioModel : implements
    DamSelectionScenarioModel ..|> ScenarioModel : (under development)
```
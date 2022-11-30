# Module for switching dams on and off
- Supports loading dam scenarios from `yaml` configuration files
- Supports programmatic dam switching
- Provides functionality for retrieving node, parameter and recorder data
- Keeps track of default parameters values
- Combines data from water resources models with the geospatial data

## UML diagram of classes in `dam_scenario.py`
```mermaid
classDiagram
    class DamType {
        <<enum>>
        ROR
        STORAGE
    }
    class ModelBasin {
        <<enum>>
        IRRAWADDY
        SALWEEN
        SITTAUNG
    }
    class DamStatus {
        <<enum>>
        ON
        OFF
        UNDEFINED
    }
    class IFCPywrNameMap {
        +ifc_to_pywr_map: dict
        +pywr_to_ifc_map: dict
        +to_pywr(ifc_name: str) str
        +to_ifc(pywr_name: str) str
    }
    IFCPywrNameMap: str _ifc_pywr_map_file$
    class IFCDamData {
        +name: str
        +data: dict
        from_dams_db(dams: AllDamsDataSources)$
        +status(long: bool) str
        +basin() ModelBasin
        +coordinates() Tuple~float~
        +dam_type() DamType
    }
    class PywrDamData {
        +name: str
        +reservoir: dict
        +turbine: dict
        +dam_type() DamType
        +max_volume() float
        +min_volume() float
        +turbine_elevation() float
    }
    class Dam {
        -_id: int
        +pywr_data: PywrDamData
        +ifc_data: IFCDamData
        +pywr_name() str
        +ifc_name() str
        +is_existing() bool
    }
    Dam: List~str~ _EXISTING_DAM_STATUSES$
    class AllDamsDataSources {
        ifc_data: GeoDataFrame
        pywr_data: dict~ModelBasin, dict~
        +available_reservoirs(basin: ModelBasin) List~str~
        +get_ifc_data(name_ifc: str) IFCDamData
        +get_dam_by_ifc_name(name: str, basin: ModelBasin) Dam
        +get_dam_by_pywr_name(name: str, basin: ModelBasin) Dam
    }
    class Scenario {
        +name: str
        +portfolio: Dict ~ModelBasin, Dict[str, DamStatus] ~
        from_file(name: str, file_name: str)$ Scenario
        +turn_on(dam_name: str, basin: ModelBasin)
        +turn_off(dam_name: str, basin: ModelBasin)
    }
    class DamCollection {
        dams: Dict~str, Dam~
        from_pywr_names(names: List~str~, source_data: AllDamsDataSources)$
    }
    class ScenarioFileCreator {
        dict_of_all_dams: Dict~str, List~str~~
        dam_data: Dict~str, Any~
        +create_preset_scenarios()
        +create_preset_scenario(file_name: str, types: ~List~str~~, statuses: ~List~str~~)
    }
    ScenarioFileCreator: str SCENARIO_FOLDER$
    DamCollection o--> Dam
    DamCollection ..> AllDamsDataSources
    Scenario --> ModelBasin
    Scenario --> DamStatus
    AllDamsDataSources --> ModelBasin
    Dam o--> PywrDamData
    Dam o--> IFCDamData
    PywrDamData ..> DamType
    IFCDamData ..> DamType
    IFCDamData ..> ModelBasin
    AllDamsDataSources --> IFCPywrNameMap
```
## UML diagram of classes in `scenario_selector.py`
```mermaid
classDiagram
    class ScenarioSetter {
        +pywr_model: PyWrModelWrapper
        +scenario: Scenario
        +defaults: dict
        +current_status: dict
        +basin() ModelBasin
        +switch_on(dam_name: str)
        +switch_off(dam_name: str)
        +apply_scenario()
        +restore_from_defaults()
        +reset_model(file_name: Path)
    }
    class PyWrModelWrapper {
        +model: Model
        +basin: ModelBasin
        +storage_nodes() List~StorageNode~
        +storagenode_names() List~str~
        +get_node(name: str) Node
        -_infer_dam_type(name: str) DamType
        +get_parameter(field_name: str, field_value: str, keyword: str, par_type: str) Parameter
        +get_hp_recorder(elev_par_name: str) Recorder
        +reload(file_name: Path)
    }
    class ScenarioSimulator {
        -pywr_model: PyWrModelWrapper
        -scenario: Scenario
        +scenario_setter: ScenarioSetter
        +apply_scenario()
        +simulate()
    }
    ScenarioSimulator o-- ScenarioSetter
    ScenarioSetter o-- PyWrModelWrapper
    ScenarioSetter o-- Scenario
```

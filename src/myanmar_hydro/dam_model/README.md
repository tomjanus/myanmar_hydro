# Collection of classes defining hydroelectric reservoir data and behaviour
All dams inherit from an `AbstractDam` object and are intended to store relevant dam information required for implementing infrastructure scenarios that define which dams are active and which dams are inactive, e.g. during simulation of models implementing dams as model components. Dam objects can be combined into DamCollections and are instantiated using information stored in external sources. For Pywr dams, this information source are Pywr model representations loaded from Pywr `.JSON` files as dictionaries. For Ifc dams, dam information comes from the Ifc geospatial database loaded from a `.shp` file into `GeoPandas` dataframe.

## IFC Dams
IFC dams contain the information stored in the IFC database of Burmese dams combined with data from other sources, such as e.g. GranD database of dams, Hydrolakes, etc. Ifc data provide information about dam type, status, and basin (among others) which are requied for derivation of pre-set dam investment scenarios, e.g. *"only existing and planned dams"* or *"existing dams and planned run off river dams"*. The information is also used in integrated simulation and optimization of water resources and spatial models for estimation of spatial metrics euch as e.g. unit greenhouse gas (GHG) emissions per reservoir, impoundment area, resettled population, etc.

### UML diagram of class hierarchy in `ifc_dams.py` and `template.py`
```mermaid
classDiagram
class ONOFFStatus {
    <<enum>>
    ON
    OFF
    UNKNOWN
}
class TypeByVolume{
    <<enum>>
    ROR
    STORAGE
    UNKNOWN
}
class ModelBasin {
    <<enum>>
    IRRAWADDY
    SALWEEN
    SITTAUNG
}
class IfcDB{
    +GeoDataFrame: data
    from_file(file)$
    +field_names(self) List~str~
    +values_by_field(field_name) List~str~ 
    +def get_dam(field_name, field_value) IfcDam
}
class AbstractDam {
    <<abstract>>
    +int: uid
    +String: name
    +ONOFFStatus: status
    +status_on()
    +status_off()
    +is_on() bool
    dam_type()* TypeByVolume    
}
class IfcDam {
    +Dict data
    from_ifc_db(name: String, dam_db: IfcDB)$
    +coordinates() Coordinate
    +dam_type() TypeByVolume
    +ifc_status() String
    +default_status() ONOFFStatus
    +basin() ModelBasin
}
class IfcDamCollection {
    +List~IfcDam~ dams
    +from_names(List~str~, IfcDB)$
}
AbstractDam <|--IfcDam : inherits from
IfcDam --> TypeByVolume : outputs
IfcDam --> ModelBasin : outputs
IfcDam --> ONOFFStatus : outputs
IfcDB --> IfcDam : creates
IfcDamCollection --> IfcDB : uses
IfcDamCollection o-- IfcDam : contains
```
## Pywr Dams
Pywr dams contain the information / data for each HP dam in the Pywr model that is sufficient to describe a hydroelectric reservoir (storage node + turbine) within a Pywr model. Collections of Pywr dams instantiated from `.JSON` / dictionary representation of a Pywr model are used during setting/resetting dam scenarios within Pywr model objects. `PywrDamCollection` objects are used as an archive of default dam parameters (e.g. when reservoir status needs to be reverted into the default "ON" status) and to keep track of the current state of dam in a that changes dynamically, e.g. in between consecutive simulation runs within a batch simulation or optimization setting.

### Class hierarchy in `pywr_dams.py` and `template.py`
```mermaid
classDiagram
class TypeByVolume{
    <<enum>>
    ROR
    STORAGE
    UNKNOWN
}
class AbstractDam {
    <<abstract>>
    +int: uid
    +String: name
    +ONOFFStatus: status
    +status_on()
    +status_off()
    +is_on() bool
    dam_type()* TypeByVolume    
}
class PywrDam {
    +PywrDamParameters data
    from_pywr_db(name: String, dam_db: PywrDB)$
    +coordinates() Coordinate
    +dam_type() TypeByVolume
    +max_volume() float
    +min_volume() float
    +turbine_elevation() float
}
class PywrDB {
    +Dict: data
    from_file(file)$
    +reservoir_names() List~str~
    +get_dam(name) PywrDam
}
class PywrDamCollection {
    from_names(pywr_names: List~str~, dam_db: PywrDB)$
    +find_by_name(dam_name: String) PywrDam
    +set_statuses(Dict[DamName, ONOFFStatus])
    +apply_scenario(scenario: InvestmentScenario)
    +switch_all_on()
    +switch_all_off()
}
AbstractDam <|--PywrDam : inherits from
PywrDam --> TypeByVolume : outputs
PywrDB --> PywrDam : creates
PywrDamCollection --> PywrDB : uses
PywrDamCollection o-- PywrDam : contains
```

## Translation (mapping) of names of dams / assets between different data sources
Names of dams in geospatial data sources differ from the names used in Pywr models. To facilitate translation of names between both datasets, we created a map that produces Pywr names from IFC database names and vice-verse.

### UML diagram of class hierarchy in `ifc_pywr_name_map.py`
The `IFCPywrNameMap` works as a dictionary between IFC dam names and dam names
in Pywr models and allows translation between the two data sets in both directions. 
```mermaid
classDiagram
class IFCPywrNameMap {
    String ifc_pywr_map_file$
    +Dict[str, str] ifc_to_pywr
    +Dict[str, str] pywr_to_ifc
    +to_pywr(ifc_name) str
    +to_ifc(pywr_name) str
}
```

## Simulation of multiple models with matching dam scenarios
### WORK IN PROGRESS...
Simulation of investment using multiple models implementing dam informations from different data sets, e.g. water-resources and geospatial models, requires that dam collections of different dam descriptions are stored in a single place and can be manipulated such that their datasets are in agreement. For this reason `DamCollection` objects need to be generalized into `MultiModelDamCollection` objects.

### UML diagram of class hierarchy in `mya_dam_collection.py`
```mermaid
classDiagram
class MyaIfcPywrDamCollection {
    +IfcDamCollection ifc_collection
    +PywrDamCollection irrawaddy_pywr_collection 
    +PywrDamCollection salween_pywr_collection
    +PywrDamCollection sittaung_pywr_collection
}
```
"""
Command Line Interface for Myanmar Hydro.
"""
from typing import Dict, Optional
import logging
import pathlib
import click
import pyfiglet
from pywr.core import Model
from myanmar_hydro.utils import add_version, split_path
from myanmar_hydro.download_inputs import download_pywr_inputs
from myanmar_hydro.dam_model.template import ModelBasin
from myanmar_hydro.dam_model.pywr_dams import PywrDB, PywrDamCollection
from myanmar_hydro.scenarios.inv_scenario import InvestmentScenario
from myanmar_hydro.scenarios.sc_model import PywrHPScenarioModel
from myanmar_hydro.pywr_model_savers import SaveByExtension, available_output_extensions
from myanmar_hydro.custom_pywr_code.parameters import (
    IrrigationWaterRequirementParameter)
from myanmar_hydro.custom_pywr_code.recorders import (
    RelativeCropYieldRecorder)
from myanmar_hydro.visualisation import visualise_networks, create_geojson_files


IrrigationWaterRequirementParameter.register()
RelativeCropYieldRecorder.register()

# Set up module logger
log = logging.getLogger(__name__)

FIGLET = True


basin_map: Dict[str, ModelBasin] = {
    "irrawaddy": ModelBasin.IRRAWADDY,
    "ayeyarwady": ModelBasin.IRRAWADDY,
    "salween": ModelBasin.SALWEEN,
    "thanlwin": ModelBasin.SALWEEN,
    "sittaung": ModelBasin.SITTAUNG}


@click.group()
@add_version
def main(figlet: bool = FIGLET) -> None:
    """------------------------ MYANMAR-HYDRO  ------------------------

You are using the Command Line Interface of myanmar_hydro, a
water resources model of Myanmar, containing hydroelectric reservoirs
and irriations schemes on a nation-wide scale.
The model was designed to run using PyWr, a generalised network resource
allocation model written in Python. https://github.com/pywr/pywr

The full documentation at : https://myanmar_hydro.readthedocs.io/en/latest/.
"""
    if figlet:
        result = pyfiglet.figlet_format("MYA-H20")
        click.echo(click.style(result, fg='blue'))


@click.command()
@click.option("-v", "--verbose", is_flag=True, 
              help="Generate more verbose outputs.")
def fetch_inputs(verbose: bool) -> None:
    """
    Fetches input data for the Burmese water resources models.
    """
    click.echo(click.style(
        "Fetching pywr input data...", bg='blue', fg='black'))
    download_pywr_inputs(verbose)
    click.echo(click.style(
        "DONE.", bg='blue', fg='black'))
    

@click.command()
@click.option("-s", "--show", is_flag=True, 
              help="Show network in browser.")
def visualise_network(show: bool) -> None:
    """Generate gejson files representing the Myanmar water resources model
    and create an interactive map based on the information in the geojson files.
    The interactive map is created using Folium - a library providing Python
    API to JavaScript `leaflet.js` 

    Args:
        show (bool): Boolean flag defining whether the generated network map
            in html should be shown after creation
    """
    create_geojson_files()
    visualise_networks(show)


@click.command()
@click.option("-m", "--model", type=click.Path(exists=True, dir_okay=False),
              required=True, help="Path to JSON file containing the Pywr model")
@click.option("-s", "--scenario", type=click.STRING,
              help="Dam configuration scenario. If not provided, model is simulated `as is`")
@click.option("-sk", "--scenario-key", type=click.STRING,
              help="Key within scenario data that applies to the model. Normally name of basin.")
@click.option("-o", "--output", type=click.Path(), multiple=True,
              help="Output file.")
@click.option("-d", "--debug", is_flag=True,
              help="Wraps execution in error handling.")
def simulate(model: str, scenario: Optional[str], scenario_key: Optional[str],
             output: Optional[str], debug: bool) -> None:
    """
    Simulates a river basin model.

    Args:
    model - path to the Pywr model JSON file
    scenario - path to the scenario YAML file
    scenario_key - usually name of basin the simulation model belongs to
    output - path to the simulation output file
    debug: a boolean flag determining whether intermediate results should be
        saved in case the simulation finishes prematurely due to some internal
        error, e.g. infeasible or unbounded solution.
    """
    _, model_file = split_path(model)
    click.echo(click.style(
        "Loading model...", blink=False, bg='blue', fg='black'))
    model_pywr = Model.load(model)
    # Get model name automatically from model file name
    if model_file:
        model_name: str = pathlib.Path(model_file).stem
    else:
        model_name = ""
    if scenario is not None:
        # Instantiate model scenario from file
        _, sc_file = split_path(scenario)
        click.echo(f"Applying scenario from file `{sc_file}`")
        investment_sc = InvestmentScenario.from_file(
            file_name=pathlib.Path(scenario), key=scenario_key)
        # Build a model dam database from file
        dam_db = PywrDB.from_file(file=pathlib.Path(model))
        # Create a dam collection with default dam settings
        dam_collection = PywrDamCollection.from_db(
            pywr_names=investment_sc.assets, dam_db=dam_db)
        dam_collection.switch_all_on()
        # Create a scenario model wrapper
        sc_model = PywrHPScenarioModel(
            model=model_pywr, master_data=dam_collection)
        sc_model.apply_scenario(scenario=investment_sc)
    else:
        sc_model = model_pywr
    if not output:
            click.echo("Output file not provided - see usage by typing 'myanmar simulate --help'. Results will not be saved.")
            click.echo(f"Available extensions, {available_output_extensions()}")
            click.echo("To save results to one of the supported formats, e.g. CSV type 'myanmar simulate [MODEL_FILE] -o [OUTPUT.csv]'")
            click.echo("Saving to multiple files is also supported, e.g. 'myanmar simulate -m [MODEL_FILE] - o [OUTPUT.csv] - o [OUTPUT.h5]'")
            if not click.confirm('Do you want to continue simulating without saving the results?'):
                exit()
    click.echo(click.style(
        f"Running model `{model_name}`", blink=False, bg='blue', fg='black'))
    sc_model.run()
    # Save results
    save_by = SaveByExtension()
    for output_file in output:
        save_by.save(sc_model, pathlib.Path(output_file))
    click.echo(click.style(
        "Calculation finished", blink=False, bg='green', fg='black'))
    

@click.command()
def optimize() -> None:
    """ """
    click.echo("Model optimization interface not yet implemented...")


main.add_command(simulate)
main.add_command(fetch_inputs)
main.add_command(visualise_network)
main.add_command(optimize)
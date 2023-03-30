"""
Module that contains the command line application.

Why does this file exist, and why not put this in __main__?

  You might be tempted to import things from __main__ later, but that will cause
  problems: the code will get executed twice:

  - When you run `python -m reemission` python will execute
    ``__main__.py`` as a script. That means there won't be any
    ``reemission.__main__`` in ``sys.modules``.
  - When you import __main__ it will get executed again (as a module) because
    there's no ``reemission.__main__`` in ``sys.modules``.

  Also see (1) from http://click.pocoo.org/5/setuptools/#setuptools-integration
"""
from typing import Dict, Optional
import logging
import pathlib
import copy
import click
import pyfiglet
from pywr.core import Model
from myanmar_hydro.utils import add_version, split_path
from myanmar_hydro.download_inputs import download_pywr_inputs
from myanmar_hydro.dam_model.template import ModelBasin
from myanmar_hydro.dam_model.pywr_dams import PywrDB, PywrDamCollection
from myanmar_hydro.scenarios.inv_scenario import InvestmentScenario
from myanmar_hydro.scenarios.sc_model import PywrHPScenarioModel
from myanmar_hydro.pywr_model_savers import SaveByExtension
from myanmar_hydro.custom_pywr_code.parameters import (
    IrrigationWaterRequirementParameter)
from myanmar_hydro.custom_pywr_code.recorders import (
    RelativeCropYieldRecorder)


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

def simulate_myanmar() -> None:
    dir_tree, model_file = split_path(model)
    if not scenario_key:
        basin = "UNKNOWN"
    else:
        try:
            basin = basin_map[basin.lower()]
        except KeyError:
            click.echo(f"Unknown river basin {basin}")
            return
    click.echo(
        f"Simulating {basin} river basin model file `{model_file}` " +
        f"in path `{dir_tree}`")
    click.echo("Loading model...\n")
    model = Model.load(model_file)
    # Get model name automatically from model file name
    model_name: str = pathlib.Path(model_file).stem
    if scenario is not None:
        # Process model scenario
        wrapped_model = PyWrModelWrapper(model, basin=basin)
        # Get scenario name automatically from scenario file name
        scenario_name: str = pathlib.Path(scenario).stem
        model_scenario = Scenario.from_file(
            name=scenario_name, file_name=scenario)
        sim = ScenarioSimulator(wrapped_model, model_scenario)
        sim.apply_scenario()
    else:
        scenario_name = "undefined"
        sim = copy.deepcopy(model)
    click.echo(click.style(
        f"Calculating model {model_name}, {scenario_name} scenario", 
        blink=False, bg='blue', fg='black'))
    try:
        sim.run()
    except RuntimeError as error:
        log.error("Error occured whilst running the model.")
        if debug and output:
            log.error(error)
            # TODO: Save intermediate output
    else:
        if output:
            # TODO: Save final results
            pass
    click.echo(click.style(
        "Calculation finished", blink=False, bg='green', fg='black'))



@click.group()
@add_version
def main(figlet: bool = FIGLET) -> None:
    """------------------------ MYANMAR-HYDRO  ------------------------

You are now using the Command line interface of myanmar_hydro, a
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
@click.option("-m", "--model", type=click.Path(exists=True, dir_okay=False),
              required=True)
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
    model_name: str = pathlib.Path(model_file).stem
    if scenario is not None:
        # Instantiate model scenario from file
        _, sc_file = split_path(scenario)
        click.echo(f"Applying scenario from file `{sc_file}`")
        investment_sc = InvestmentScenario.from_file(
            file_name=pathlib.Path(scenario), key=scenario_key)
        # Build a model dam database from file
        dam_db = PywrDB.from_file(file=model)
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
    click.echo(click.style(
        f"Running model `{model_name}`", blink=False, bg='blue', fg='black'))
    sc_model.run()
    # Save results
    if output:
        # Convert Pywr model outputs to a dataframe
        df_out = sc_model.model.to_dataframe()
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
main.add_command(optimize)
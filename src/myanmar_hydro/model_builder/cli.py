"""
Simple command line inteface (CLI) for model building tasks.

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
from functools import partial
import logging
import pathlib
import click
import pyfiglet
from myanmar_hydro.utils import \
    add_version, get_package_file, load_json, read_config
from myanmar_hydro.model_builder.transformation import \
    model_files_per_basin, Transformation
from .transformations import (
    add_coordinates_to_rain_evap_nodes, add_crop_demands, modify_irrig_returns,
    riv_to_res_abstractions, parameterize_irr_abstractions
)

FIGLET = True

# Set up module logger
# Set up module logger
logFormatter = logging.Formatter(fmt=' %(name)s :: %(levelname)s :: %(message)s')
loggerName = pathlib.Path(__file__).stem
logger = logging.getLogger(loggerName)
logger.setLevel(logging.DEBUG)
# create console handler
consoleHandler = logging.StreamHandler()
consoleHandler.setLevel(logging.WARNING)
consoleHandler.setFormatter(logFormatter)


CROP_COEFFICIENTS_FILE = "config/crops/pywr_irrigation_Kc.json"
IRR_DEMAND_CONFIG_FILE = "config/irrigation_demand_config.yaml"
CROP_COMPOSITION_FILE = "config/crops/pywr_irrigation_crop_composition.json"
AGG_RES_LIST_FILE = "config/agricultural_reservoir_list.yaml"
AGG_RES_CONFIG_FILE = "config/agricultural_reservoir_config.yaml"
MRF_CONFIG_FILE = "config/rivergauge_flows.json"


@click.group()
@add_version
def main(figlet: bool = FIGLET) -> None:
    """------------------------ MYANMAR-MODEL-BUILDER  ------------------------
    You are now using the Command line interface of myanmar_hydro, a
    water resources model of Myanmar, containing hydroelectric reservoirs
    and irriations schemes on a nation-wide scale.
    The model was designed to run using PyWr, a generalised network resource
    allocation model written in Python. https://github.com/pywr/pywr

    The full documentation at : https://myanmar_hydro.readthedocs.io/en/latest/.
    """
    if figlet:
        result = pyfiglet.figlet_format("MODEL-BUILDER")
        click.echo(click.style(result, fg='blue'))


@click.command()
@click.option("-o", "--output-dir", default=None, type=click.STRING,
              help="Output files path.")
@click.option('--verbose', '-v', is_flag=True, help="Prints additional output.")
def add_coordinates(output_dir: Optional[str], verbose: bool) -> None:
    """Adds coordinates to rain and evaporation nodes that do not have the
    position attribute"""
    if output_dir is None:
        output_dir = get_package_file(
            "../../outputs/models_with_coordinates")
    for _, model_files in model_files_per_basin.items():        
        for input_file in model_files:
            click.echo("Adding coordinates to rain and evaporation nodes...")
            if verbose:
                click.echo(f"Modyfing input file {input_file}")
            pywr_model: Dict = load_json(get_package_file(input_file))
            file_name = pathlib.Path(input_file).parts[-1]
            output_file = output_dir / file_name
            coord_transformation = Transformation(
                input_model=pywr_model, output_file=output_file)
            coord_transformation.apply_transformations(
                [add_coordinates_to_rain_evap_nodes])
            if verbose:
                click.echo(f"Saving model to {output_file}")
            coord_transformation.save_output()    
    click.echo("Done...")


@click.command()
@click.option("-fkc", "--kc-file", default=None, type=click.STRING,
              help="Crop coefficient vectors.")
@click.option("-fic", "--iconf-file", default=None, type=click.STRING,
              help="Irrigation demand configuration.")
@click.option("-fcc", "--comp-file", default=None, type=click.STRING,
              help="Crop composition.")
@click.option("-cdb", "--crop-db-url",
              default="../../../model_inputs/crop_parameters.json", 
              type=click.STRING, help="Crop database url.")
@click.option("-o", "--output-dir", default=None, type=click.STRING,
              help="Output files path.")
@click.option('--verbose', '-v', is_flag=True, help="Prints additional output.")
def add_irr_parameters(
        kc_file: Optional[str], iconf_file: Optional[str],
        comp_file: Optional[str], crop_db_url: str, output_dir: Optional[str], 
        verbose: bool) -> None:
    """Replaces max_flow parameter of agricultural demand nodes with custom
    IrrigationWaterParameter"""
    click.echo("Adding custom irrigation parameters to Myanmar models....")
    if kc_file is None:
        crop_coefficients: Dict = read_config(get_package_file(
            CROP_COEFFICIENTS_FILE))
    else:
        crop_coefficients: Dict = read_config(kc_file)
    if iconf_file is None:
        irr_config: Dict = read_config(
            get_package_file(IRR_DEMAND_CONFIG_FILE))
    else:
        irr_config: Dict = read_config(iconf_file)     
    if comp_file is None:
        irr_param: Dict = read_config(
            get_package_file(CROP_COMPOSITION_FILE))
    else:
        irr_param: Dict = read_config(comp_file)
    if output_dir is None:
        output_dir = get_package_file(
            "../../outputs/models_with_custom_irrigation")
    for basin in irr_config.keys():
        if verbose:
            click.echo(f"Processing basin: {basin}")
        # Iterate through models for each basin
        for model_file in model_files_per_basin[basin]:
            pywr_model: Dict = load_json(get_package_file(model_file))
            file_name = pathlib.Path(model_file).parts[-1]
            output_file = output_dir / basin / file_name
            add_custom_irr_parameters = partial(
                add_crop_demands, basin=basin, 
                crop_coefficients=crop_coefficients,
                irrigation_config=irr_config,
                irrigation_scheme_param=irr_param, crop_db_url=crop_db_url)
            irr_transformation = Transformation(
                input_model=pywr_model, output_file=output_file)
            irr_transformation.apply_transformations(
                [add_custom_irr_parameters])
            if verbose:
                click.echo(f"Saving model to {output_file}")
            irr_transformation.save_output()    
    click.echo("Done...")


@click.command()
@click.option("-fic", "--iconf-file", default=None, type=click.STRING,
              help="Irrigation demand configuration.")
@click.option("-o", "--output-dir", default=None, type=click.STRING,
              help="Output files path.")
@click.option('--verbose', '-v', is_flag=True, help="Prints additional output.")
def modify_irr_returns(
        iconf_file: Optional[str], output_dir: Optional[str], 
        verbose: bool) -> None:
    """Replaces irrigation returns with agg parameter with return nodes +
    aggregated return node"""
    click.echo("Adding custom irrigation parameters to Myanmar models....")
    if iconf_file is None:
        irr_config: Dict = read_config(
            get_package_file(IRR_DEMAND_CONFIG_FILE))
    else:
        irr_config: Dict = read_config(iconf_file)
    if output_dir is None:
        output_dir = get_package_file(
            "../../outputs/models_with_mod_returns")
    for basin in irr_config.keys():
        if verbose:
            click.echo(f"Processing basin: {basin}")
        for model_file in model_files_per_basin[basin]:
            pywr_model: Dict = load_json(get_package_file(model_file))
            file_name = pathlib.Path(model_file).parts[-1]
            output_file = output_dir / basin / file_name
            mod_irr_returns = partial(
                modify_irrig_returns, basin=basin,
                irrigation_config=irr_config, return_fraction=0.2)
            ret_transformation = Transformation(
                input_model=pywr_model, output_file=output_file)
            ret_transformation.apply_transformations(
                [mod_irr_returns])
            if verbose:
                click.echo(f"Saving model to {output_file}")
            ret_transformation.save_output()
    click.echo("Done...")


@click.command()
@click.option("-frc", "--rconf-file", default=None, type=click.STRING,
              help="Irrigation reservoir config file.")
@click.option("-o", "--output-dir", default=None, type=click.STRING,
              help="Output files path.")
@click.option('--verbose', '-v', is_flag=True, help="Prints additional output.")
def river_to_res_abstractions(
        rconf_file: Optional[str], output_dir: Optional[str],
        verbose: bool) -> None:
    """Converts selected river abstracions to abstractions from reservoirs.
    Parameterizes reservoirs with volumes and operating rules."""
    click.echo("Converting selected river abstractios to abstractiosns from reservoirs....")
    if rconf_file is None:
        rconf: Dict = read_config(
            get_package_file(AGG_RES_CONFIG_FILE))
    else:
        rconf: Dict = read_config(rconf_file)
    if output_dir is None:
        output_dir = get_package_file(
            "../../outputs/models_with_irr_reservoirs")
    for basin in rconf.keys():
        if verbose:
            click.echo(f"Processing basin: {basin}")
        for model_file in model_files_per_basin[basin]:
            pywr_model: Dict = load_json(get_package_file(model_file))
            file_name = pathlib.Path(model_file).parts[-1]
            output_file = output_dir / basin / file_name
            # Initialize transformation function
            add_irr_reservoirs = partial(
                riv_to_res_abstractions, res_config=rconf, basin=basin)
            irr_res_transformation = Transformation(
                input_model=pywr_model, output_file=output_file)
            # Apply transformation
            irr_res_transformation.apply_transformations(
                [add_irr_reservoirs])
            if verbose:
                click.echo(f"Saving model to {output_file}")
            irr_res_transformation.save_output()
    click.echo("Done...")


@click.command()
@click.option("-fic", "--iconf-file", default=None, type=click.STRING,
              help="Irrigation demand configuration.")
@click.option("-mrfc", "--mrf-file", default=None, type=click.STRING,
              help="Min. Res. Flows in rivergauge nodes.")
@click.option("-o", "--output-dir", default=None, type=click.STRING,
              help="Output files path.")
@click.option('--verbose', '-v', is_flag=True, help="Prints additional output.")
def parameterize_abstractions(
        iconf_file: Optional[str], mrf_file: Optional[str], 
        output_dir: Optional[str], verbose: bool) -> None:
    """Parameterize irriagation water abstractions"""
    click.echo("Adding custom irrigation parameters to Myanmar models....")
    if iconf_file is None:
        irr_config: Dict = read_config(
            get_package_file(IRR_DEMAND_CONFIG_FILE))
    else:
        irr_config: Dict = read_config(iconf_file)
    if mrf_file is None:
        mrf_config: Dict = read_config(
            get_package_file(MRF_CONFIG_FILE))
    else:
        mrf_config: Dict = read_config(mrf_file)        
    if output_dir is None:
        output_dir = get_package_file(
            "../../outputs/models_with_parameterized_irr")
    for basin in irr_config.keys():
        if verbose:
            click.echo(f"Processing basin: {basin}")
        for model_file in model_files_per_basin[basin]:
            pywr_model: Dict = load_json(get_package_file(model_file))
            file_name = pathlib.Path(model_file).parts[-1]
            output_file = output_dir / basin / file_name
            irr_par_transformation = Transformation(
                input_model=pywr_model, output_file=output_file)
            par_irr_abstractions_part = partial(
                parameterize_irr_abstractions,
                basin=basin,
                irrigation_config=irr_config,
                mrf_config=mrf_config)
            # Apply transformation
            irr_par_transformation.apply_transformations(
                [par_irr_abstractions_part])
            if verbose:
                click.echo(f"Saving model to {output_file}")
            irr_par_transformation.save_output()
        
    click.echo("Done...")


# Register commands with click
main.add_command(add_coordinates)
main.add_command(add_irr_parameters)
main.add_command(modify_irr_returns)
main.add_command(river_to_res_abstractions)
main.add_command(parameterize_abstractions)
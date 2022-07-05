#!/usr/bin/python3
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
import sys
import logging
import pathlib
import click
import pyfiglet
from pywr.core import Model
import myanmar_hydro
from myanmar_hydro.utils import add_version, load_yaml, get_package_file

# Set up module logger
log = logging.getLogger(__name__)

FIGLET = True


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
@click.option("-b", "--basin", type=click.STRING,
              default="Irrawaddy",
              help="Simulated River Basins.")
@click.option("-v", "--version", type=click.STRING,
              default="base",
              help="Simulation model variant.")
@click.option("-d", "--debug", is_flag=True,
              help="Wraps execution in error handling.")
@click.option("-o", "--output", type=click.STRING,
              help="Output file path.")
def simulate(basin: str, version: str, debug: bool, output) -> None:
    """
    Simulates a given list of river basins and a given scenario.

    Args:
    basins: JSON file with information about catchment and reservoir
        related inputs.
    scenario: Paths of outputs files.
    """
    simu_config = load_yaml(file_path=get_package_file(
        'config', 'model_file_config.yaml'))
    print(simu_config)
    sys.exit(1)
    click.echo(
        f"Simulating rivers basin '{basins}' model version '{version}'.")
    click.echo("Loading models...\n")
    model_file = 'Salween_pywr_historical_southampton_old_Kc.json'
    model = Model.load(model_file)
    click.echo(click.style(
        "Calculating models...", blink=True, bg='blue', fg='white'))
    try:
        model.run()
    except RuntimeError as error:
        log.error("Error occured whilst running the model.")
        if debug:
            log.error(error)
    click.echo(click.style(
        "Calculation finished", blink=False, bg='green', fg='white'))


def optimize():
    """ """


main.add_command(simulate)

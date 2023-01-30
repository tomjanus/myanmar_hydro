"""Package-wide utility functions."""
import sys
from typing import Callable, Optional, Dict
import pathlib
from packaging import version
import requests
import yaml
import toml
import json
import myanmar_hydro

#  Data URL
IRRAWADDY = "https://www.dropbox.com/sh/ap1x9rdmox39np1/AAAVTe_aNUYeYNcj5kWek81la?dl=0"
SALWEEN = "https://www.dropbox.com/sh/a3ni6w8xthd7xxj/AABlpfwW_AoZf_5cg0NUz-KWa?dl=0"
SITTAUNG = "https://www.dropbox.com/sh/ai43x8a8nbe69rh/AAAZrVsHqxkEjQ4UseOOzoCAa?dl=0"
README = "https://www.dropbox.com/s/zxue43pavpuq8ge/README.md?dl=0"


def add_version(fun: Callable) -> Callable:
    """Adds version of the tool to the help heading.

    Params:
        fun: Function to decorate
    Returns:
        Decorated function
    """
    doc = fun.__doc__
    fun.__doc__ = "Package " + myanmar_hydro.__name__ + " v" + \
        myanmar_hydro.__version__ + "\n\n" + doc
    return fun


def load_yaml(file_path: pathlib.Path) -> dict:
    """Conditional yaml file loader depending on the installed yaml package
    version.

    Args:
        file: path to the yaml file.
    Returns:
        A dictionary representation of the yaml file.
    """
    with open(file_path, encoding='utf-8') as file_handle:
        if version.parse(yaml.__version__) < version.parse("5.1"):
            loaded_yaml = yaml.load(file_handle)
        else:
            loaded_yaml = yaml.load(file_handle, Loader=yaml.FullLoader)
    return loaded_yaml


def load_toml(file_path: pathlib.Path) -> dict:
    """Load toml file"""
    return toml.load(file_path)


def load_json(file_path: pathlib.Path) -> dict:
    """Load json file"""
    with open(file_path, 'r', encoding='utf-8') as file_handle:
        return json.load(file_handle)


def save_to_yaml(data: dict, file_path: pathlib.Path) -> None:
    """ """
    with open(file_path, encoding='utf-8', mode='w') as outfile:
        yaml.dump(data, outfile, default_flow_style=False)


def save_to_json(file_name: pathlib.Path, data: Dict) -> None:
    """Save contents of a dictionary into json file"""
    with open(file_name, "w", encoding="utf-8") as outfile:
        json.dump(data, outfile, indent=4)


def get_package_file(*folders: str) -> pathlib.PosixPath:
    """Imports package data using importlib functionality.

    Args:
        *folers: comma-separated strings representing path to the packaged data
            file.
    Returns:
        A os-indepenent posix path of the data file.
    """
    # Import the package based on Python's version
    if sys.version_info < (3, 9):
        # importlib.resources either doesn't exist or lacks the files()
        # function, so use the PyPI version:
        import importlib_resources
    else:
        # importlib.resources has files(), so use that:
        import importlib.resources as importlib_resources

    pkg = importlib_resources.files("myanmar_hydro")
    # Append folders to package-wide posix path
    pkg = pathlib.Path.joinpath(pkg, '/'.join(folders))
    return pkg


def read_config(
        file_path: pathlib.Path,
        config_type: Optional[str] = None) -> dict:
    """
    Reads the config `.yaml` '.toml' or '.json' file with configuration
    data and returns a config dictionary.

    Args:
        file_name: path to the configuration file.
        config_type: type of the configuration file
    """
    load_functions = {
        'yaml': load_yaml,
        'toml': load_toml,
        'json': load_json}
    if config_type is None:
        "Infer config type from file extension"
        config_type = file_path.suffix.replace(".", "")
    try:
        call_function = load_functions[config_type]
        return call_function(file_path=file_path)
    except KeyError:
        return {}

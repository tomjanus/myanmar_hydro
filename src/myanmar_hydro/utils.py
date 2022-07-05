"""Package-wide utility functions."""
import sys
from typing import Callable
import pathlib
from packaging import version
import requests
import yaml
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


def fetch_inputs() -> None:
    """ """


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

"""Package-wide utility functions."""
import sys
import hashlib
from typing import Callable, Optional, Dict, Union, Tuple
import pathlib
from packaging import version
import time
import yaml
import toml
import json
import myanmar_hydro


SplitPath = Tuple[pathlib.Path, Optional[pathlib.Path]]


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
    """Save contents of a dictionary into yaml file"""
    with open(file_path, encoding='utf-8', mode='w') as outfile:
        yaml.dump(data, outfile, default_flow_style=False)


def save_to_json(file_name: pathlib.Path, data: Dict) -> None:
    """Save contents of a dictionary into json file"""
    with open(file_name, "w", encoding="utf-8") as outfile:
        json.dump(data, outfile, indent=4)


def get_package_file(*folders: str) -> pathlib.PosixPath:
    """Imports package data using importlib functionality.

    Args:
        *folders: comma-separated strings representing path to the packaged data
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


def get_file_type(file_path: pathlib.Path) -> str:
    """Infers file type from file extension"""
    return file_path.suffix.replace(".", "").lower()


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
        # Infer config type from file extension
        config_type = get_file_type(file_path)
    try:
        call_function = load_functions[config_type]
        return call_function(file_path=file_path)
    except KeyError:
        return {}


def md5(file_name: Union[str, pathlib.Path], chunk_size: int = 4) -> str:
    """ Generate MD5 checksum of a file
    Args:
        file_name: path to the file for which MD5 sum needs to be calculated
        chunk_size: size of the file chunk to be read (in KB)
    """
    hash_md5 = hashlib.md5()
    with open(file_name, "rb") as f_handle:
        for chunk in iter(lambda: f_handle.read(chunk_size * 1024), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def split_path(input_path: Union[str, pathlib.Path]) -> SplitPath:
    """Split path into the parent directory tree and the file name."""
    if isinstance(input_path, str):
        input_path = pathlib.Path(input_path)
    if not input_path.suffix:
        # Provided input path is a path of directories (assuming each file 
        # needs an extension - not True in Unix but we make this assumption here
        return (input_path, None)
    return (input_path.parent, input_path.name)


def is_directory(input_path: pathlib.Path) -> bool:
    """Check if the path is a directory by checking if split_path returns file
    """
    return (split_path(input_path)[1] is None)


def timeit(func):
    """Wrapper for timing executions of functions"""
    def wrapper(*args, **kwargs):
        tic = time.perf_counter()
        func(*args, **kwargs)
        toc = time.perf_counter()
        print(f"Execution time: {toc - tic:0.4f} seconds")
    return wrapper
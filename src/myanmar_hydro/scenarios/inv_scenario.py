""" """
from __future__ import annotations
from typing import Dict, List, Optional
import pathlib
from dataclasses import dataclass
from myanmar_hydro.utils import read_config, save_to_yaml
from myanmar_hydro.app_logger import create_logger
from myanmar_hydro.dam_model.template import ONOFFStatus

# Create a logger
logger = create_logger(logger_name=__name__)

AssetName = str
AssetStatus = str

ON_STATUSES = ['on', 'true', 'yes', 'active']
OFF_STATUSES = ['off', 'false', 'no', 'inactive']


class WrongAssetStatusDictFormat(Exception):
    """ """


class ScenarioKeyNotFound(Exception):
    """
     Attributes:
        file: str name of the scenario file containing scenario data
        data :dict source data
        kay :str source data key that has not been found
    """
    def __init__(self, file: str, data: Dict, key: str):
        message_1: str = f"Key {key} not found in file {file}\n"
        available_keys = ", ".join(list(data.keys()))
        message_2: str = f"Available keys: {available_keys}"
        message = message_1 + message_2
        super().__init__(message)


@dataclass
class InvestmentScenario:
    """Container for investment options

    Allows modification of configuration dictionaries and saving them into
    investment configuration files.
    """
    config: Dict[AssetName, ONOFFStatus]

    @staticmethod
    def text_to_status(txt_status: str) -> ONOFFStatus:
        """Convert textual status descriptions to enumerated type"""
        if txt_status.lower() in ON_STATUSES:
            return ONOFFStatus.ON
        if txt_status.lower() in OFF_STATUSES:
            return ONOFFStatus.OFF
        return ONOFFStatus.UNKNOWN
    
    @staticmethod
    def status_to_txt(status: ONOFFStatus) -> str:
        """Converted enumerated type statuses to textual representation"""
        if status == ONOFFStatus.ON:
            return "on"
        if status == ONOFFStatus.OFF:
            return "off"
        return "unknown"

    @classmethod
    def from_file(
            cls, file_name: pathlib.Path, 
            key: Optional[str] = None) -> InvestmentScenario:
        """Read configuration from config file. Multiple file formats are
        supported but YAML file format is preferred."""
        def _validate_data(data: Dict) -> bool:
            """Validate the dictionary of dam names - txt dam statuses"""
            for dict_key, value in data.items():
                if isinstance(value, dict) and isinstance(dict_key, str):
                    msg1: str = \
                        "Asset statuses should be strings but are dictionaries\n"
                    msg2: str = \
                        "You may be trying to read from config file with multiple models\n"
                    msg = msg1 + msg2
                    if key is None:
                        msg3: str = "Use key to narrow down data"
                        msg = msg + msg3
                    raise WrongAssetStatusDictFormat(msg)
                if not (isinstance(value, str) and isinstance(dict_key, str)):
                    msg = "Asset status data not in Dict[str, str] format"
                    raise WrongAssetStatusDictFormat(msg)
            return True
        
        data: Dict = read_config(file_name)
        if key is not None:
            try:
                data = data[key]
            except KeyError as exc:
                raise ScenarioKeyNotFound(
                    file_name.as_posix(), data, key) from exc
        # Check if data has the right format
        _validate_data(data)
        for name, txt_status in data.items():
            data[name] = cls.text_to_status(txt_status)
        return cls(config=data)
    
    @property
    def assets(self) -> List[str]:
        return list(self.config.keys())

    def to_yaml(self, file_path: pathlib.Path) -> None:
        """Save scenario configuration to yaml confiog file"""
        output_config = self.config.copy()
        for name, status in output_config.items():
            output_config[name] = self.status_to_txt(status)
        save_to_yaml(output_config, file_path)

    def switch_on(self, asset_name: AssetName) -> None:
        """Locally change scenario configuration by switching some assets on
        , e.g. for modification of `default` configuration files"""
        if asset_name in self.config.keys():
            self.config[asset_name] = ONOFFStatus.ON
        else:
            logger.warning("Asset with name %s does not exist", asset_name)

    def switch_off(self, asset_name: AssetName) -> None:
        """Locally change scenario configuration by switching some assets off
        , e.g. for modification of `default` configuration files"""
        if asset_name in self.config.keys():
            self.config[asset_name] = ONOFFStatus.OFF
        else:
            logger.warning("Asset with name %s does not exist", asset_name)
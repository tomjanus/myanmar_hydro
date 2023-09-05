"""Model saving strategies for pywr model outputs"""
from typing import ClassVar, List, Protocol, Set, Type, Iterable
import sys
import pathlib
from dataclasses import dataclass, field
import pandas as pd
from pywr.core import Model as PywrModel
from myanmar_hydro.app_logger import create_logger


pywr_saver_logger = create_logger(__name__)


class PywrModelOutputSaver(Protocol):
    """Interface for pywr model output saving strategies"""
    def __call__(
            self, model: PywrModel, output_file: pathlib.Path) -> None:
        """ """


@dataclass
class PywrModelOutputToCSV:
    """Saver for Pywr model outputs to CSV files."""
    strict: bool = False
    # Supported extensions
    extensions: ClassVar[List[str]] = ['.csv']

    def __call__(
            self, model: PywrModel, output_file: pathlib.Path) -> None:
        if output_file.suffix not in self.extensions and self.strict:
            pywr_saver_logger.warning(
                "File extension %s does not match the saver type. " +
                "Change extension or run with `strict` flag set to False.",
                output_file.suffix)
            return
        data: pd.DataFrame = model.to_dataframe()
        data.to_csv(output_file)


@dataclass
class PywrModelOutputToExcel:
    """Saver for Pywr model outputs to EXCEL files."""
    strict: bool = False
    # Supported extensions
    extensions: ClassVar[List[str]] = ['.xls', '.xlsx']

    def __call__(
            self, model: PywrModel, output_file: pathlib.Path) -> None:
        if output_file.suffix not in self.extensions and self.strict:
            pywr_saver_logger.warning(
                "File extension does not match the saver type. " +
                "Change extension or run with `strict` flag set to False.",
                output_file.suffix)
            return
        data: pd.DataFrame = model.to_dataframe()
        data.to_excel(output_file)


@dataclass
class PywrModelOutputToHDF:
    """Saver for Pywr model outputs to HDF files."""
    strict: bool = False
    hdfstore: bool = False
    # Supported extensions
    extensions: ClassVar[List[str]] = ['.hdf', '.h5']

    def __call__(
            self, model: PywrModel, output_file: pathlib.Path) -> None:
        if output_file.suffix not in self.extensions and self.strict:
            pywr_saver_logger.warning(
                "File extension %s does not match the saver type. " +
                "Change extension or run with `strict` flag set to False.",
                output_file.suffix)
            return
        if self.hdfstore:
            # Build the output in an iterative way one by one using dataframe
            # objects from individual model recorders.
            with pd.HDFStore(output_file, mode='w') as store:
                for recorder in model.recorders:
                    if hasattr(recorder, 'to_dataframe'):
                        recorded_data = recorder.to_dataframe()
                        store[recorder.name] = recorded_data
        else:
            data: pd.DataFrame = model.to_dataframe()
            data.to_hdf(output_file, key="df")


class PywrModelOutputToPickle:
    """Saver for Pywr model outputs in Pickle format."""
    strict: bool = False
    # Supported extensions
    extensions: ClassVar[List[str]] = ['.pickle']

    def __call__(
            self, model: PywrModel, output_file: pathlib.Path) -> None:
        if output_file.suffix not in self.extensions and self.strict:
            pywr_saver_logger.warning(
                "File extension does not match the saver type. " +
                "Change extension or run with `strict` flag set to False.",
                output_file.suffix)
            return
        data: pd.DataFrame = model.to_dataframe()
        data.to_pickle(output_file)


class PywrModelOutputToParquet:
    """Saver for Pywr model outputs in Parquet format."""
    strict: bool = False
    compression: str = 'snappy'
    # Supported extensions
    extensions: ClassVar[List[str]] = ['.parquet', '.parquet.gzip']

    def __call__(
            self, model: PywrModel, output_file: pathlib.Path) -> None:
        if output_file.suffix not in self.extensions and self.strict:
            pywr_saver_logger.warning(
                "File extension does not match the saver type. " +
                "Change extension or run with `strict` flag set to False.",
                output_file.suffix)
            return
        data: pd.DataFrame = model.to_dataframe()
        if output_file.suffix == '.parquet.gzip':
            self.compression = 'gzip'
        data.to_parquet(output_file, compression=self.compression)


class PywrModelOutputToFeather:
    """Saver for Pywr model outputs in Feather format"""
    strict: bool = False
    # Supported extensions
    extensions: ClassVar[List[str]] = ['.feather']

    def __call__(
            self, model: PywrModel, output_file: pathlib.Path) -> None:
        if output_file.suffix not in self.extensions and self.strict:
            pywr_saver_logger.warning(
                "File extension does not match the saver type. " +
                "Change extension or run with `strict` flag set to False.",
                output_file.suffix)
            return
        data: pd.DataFrame = model.to_dataframe()
        data.to_feather(output_file)


def save_pywr_model(
        model: PywrModel,
        output_file: pathlib.Path,
        save_strategy: PywrModelOutputSaver) -> None:
    """Save pywr model outputs saved as Pandas dataframes to an output file.
    Args:
        model: Pywr model (with simulation outputs, i.e. after `model.run()`)
        output_file: path to output file, including file extension.
        hdf_store: flag setting a HDF storage option. If False, the H5 file is
            stored using Pandas to_hdf() method, otherwise Pandas HDFStore is be
            used for building the H5 file incrementally.
    """
    save_strategy(model, output_file)


OUTPUT_SAVERS: Set[Type[PywrModelOutputSaver]] = (
    PywrModelOutputToCSV, PywrModelOutputToExcel, PywrModelOutputToFeather,
    PywrModelOutputToHDF, PywrModelOutputToPickle, PywrModelOutputToParquet)


def available_output_extensions() -> str:
    ext_list: List[str] = []
    for saver in OUTPUT_SAVERS:
        ext_list.extend(saver.extensions)
    return ", ".join(ext_list)


@dataclass
class SaveByExtension:
    """Saves pywr model output to a file using output saving strategy
    determined via file extension."""
    savers: Set[Type[PywrModelOutputSaver]] = field(default_factory=set)
    
    def __post_init__(self) -> None:
        """ """
        self.register_multiple(savers=OUTPUT_SAVERS)

    def register(self, saver: Type[PywrModelOutputSaver]) -> None:
        """Register saving strategy"""
        self.savers.add(saver)
        
    def register_multiple(
            self, savers: Iterable[Type[PywrModelOutputSaver]]) -> None:
        """Register saving strategy from a list of strategies"""
        try:
            for saver in savers:
                self.savers.add(saver)
        except TypeError:
            pywr_saver_logger.error("%s is not iterable", savers)

    def save(self, model: PywrModel, output_file: pathlib.Path) -> None:
        """Try saving the file with one of the available strategies."""
        file_extension: str = output_file.suffix
        for saver in self.savers:
            if file_extension in saver.extensions:
                save_pywr_model(model, output_file, saver())
                break
        else:
            pywr_saver_logger.warning(
                "File extension %s not recognized", file_extension)


if __name__ == "__main__":
    """A quick test with a mockup model object"""
    save_by = SaveByExtension()
    save_by.register_multiple(PywrModelOutputToExcel)
    print(save_by.savers)
    sys.exit("Finish earlier")
    class MockPywrModel:
        """Mock PywrModel object for testing output saving strategies"""
        data = {'col1': [1, 2], 'col2': [3, 4]}

        def to_dataframe(self) -> pd.DataFrame:
            return pd.DataFrame(data=self.data)

    mock_model = MockPywrModel()
    file_names = [
        'csv_output.csv', 'excel_output.xlsx', 'hdf_output.h5',
        'pickled_output.pickle', 'parquet_output.paquet',
        'feather_output.feather']
    strategies = [
        PywrModelOutputToCSV(), PywrModelOutputToExcel(), 
        PywrModelOutputToHDF(), PywrModelOutputToPickle(),
        PywrModelOutputToParquet(), PywrModelOutputToFeather()]
    for file_name, strategy in zip(file_names, strategies):
        save_pywr_model(
            model=mock_model,
            output_file=pathlib.Path(file_name),
            save_strategy=strategy)
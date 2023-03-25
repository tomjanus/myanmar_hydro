"""Conditional downloading of input files from Google GDrive"""
from myanmar_hydro.download import (
    download_from_url, file_valid, GDriveFileDownloader)
from myanmar_hydro.utils import get_package_file, read_config


# Model inputs directory relative to the package root
REL_INPUTS_DIR = "../../model_inputs"


def download_pywr_inputs(verbose: bool = True) -> None:
    """Download pywr input data using the information stored in the file
    manifesto file."""
    data_config = read_config(
        file_path=get_package_file("config/data_config.toml"))
    pywr_inputs = data_config['bin_data']['pywr_inputs']
    md5_manifesto = pywr_inputs['manifesto_md5']
    url_manifesto = pywr_inputs['url_manifesto']
    manifesto_filename = pywr_inputs['manifesto_filename']
    # Download the manifesto
    manifesto_path = get_package_file(REL_INPUTS_DIR, manifesto_filename)
    download_from_url(
        url=url_manifesto, 
        output_path=manifesto_path,
        downloader=GDriveFileDownloader(),
        update=True,
        relative_path=False,
        checksum=md5_manifesto,
        verbose=verbose)
    # Download files from the manifesto
    if file_valid(file_path=manifesto_path, valid_hash=md5_manifesto):
        manifesto = read_config(manifesto_path)
        for url_link, file_data in manifesto.items():
            download_from_url(
                url=url_link,
                output_path=get_package_file(REL_INPUTS_DIR) /
                    file_data['path'] / file_data['file_name'],
                downloader=GDriveFileDownloader(),
                update=True,
                relative_path=False,
                checksum=file_data['md5sum'],
                verbose=verbose)


if __name__ == "__main__":
    download_pywr_inputs(verbose=False)
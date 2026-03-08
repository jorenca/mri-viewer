from pathlib import Path
import logging

import pydicom


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_dicom_files(directory: str):
    """Yield all DICOM files from the specified directory and its subdirectories."""
    directory = Path(directory)

    for path in directory.rglob("*"):
        if path.is_file() and (path.suffix.lower() in (".dcm",  "")):
            yield path


def get_relevant_dicom_files(directory: str):
    """Get DICOM files from relevant subdirectories and check for Gd-enhanced lesions."""
    all_dcom_files = list(load_dicom_files(directory))
    logger.info(f'Found {len(all_dcom_files)} potential DICOM files in {directory}')

    processed_files_count = 0

    for dicom_path in all_dcom_files:
        # logger.debug(f'Processing DCOM at {dicom_path}')

        dcm = pydicom.dcmread(dicom_path)

        if 'SeriesNumber' not in dcm:
            continue

        processed_files_count = processed_files_count + 1

        yield dicom_path, dcm, processed_files_count, len(all_dcom_files)

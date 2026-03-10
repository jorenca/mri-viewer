from datetime import datetime
import math
import logging
from collections import Counter

import numpy as np
from scipy import stats as st
from pydicom.dataset import FileDataset
from scipy.spatial.transform import Rotation as R


logger = logging.getLogger(__name__)


def extract_dcom_datetime(dcom_datetime: str) -> datetime:
    try:
        return datetime.strptime(dcom_datetime, "%Y%m%d %H%M%S.%f")
    except ValueError:
        return datetime.strptime(dcom_datetime, "%Y%m%d %H%M%S")


def extract_dcom_study_date(dcom) -> datetime:
    return extract_dcom_datetime(f"{dcom.StudyDate} {dcom.StudyTime}")


def extract_dcom_acquisition_date(dcom) -> datetime | None:
    if 'AcquisitionDate' not in dcom:
        return None

    return extract_dcom_datetime(f'{dcom.AcquisitionDate} {dcom.AcquisitionTime}')


def global_normalize_pixel_data(image_sequence):
    global_min = min([np.min(image) for image in image_sequence])
    global_max = min([np.max(image) for image in image_sequence])

    return [
        (image - global_min) / (global_max - global_min)
        for image in image_sequence
    ]


def are_slices_inverted(ordered_dcoms: list[FileDataset]) -> bool:
    dcom = ordered_dcoms[0]

    image_orientation_patient = dcom.ImageOrientationPatient
    row_cosines = np.array(image_orientation_patient[:3])
    col_cosines = np.array(image_orientation_patient[3:])
    normal = np.cross(row_cosines, col_cosines)

    slice_delta = np.array(ordered_dcoms[-1].ImagePositionPatient) - np.array(ordered_dcoms[0].ImagePositionPatient)

    # If not same sign (+ or -), then the dcoms come in reverse order
    return (max(slice_delta, key=abs) > 0) != (max(normal, key=abs) > 0)


def calculate_z_spacing(ordered_dcoms: list[FileDataset]) -> float | None:
    if len(ordered_dcoms) == 0:
        return None

    if len(ordered_dcoms) < 2:  # fallback
        if 'SliceThickness' not in ordered_dcoms[0]:
            return None

        thickness_str = ordered_dcoms[0].SliceThickness
        return float(thickness_str) if thickness_str else None

    # Z spacing from actual slice positions
    z_positions_po = [
        round(math.sqrt(sum(
            abs(ordered_dcoms[slide_index].ImagePositionPatient[i] - ordered_dcoms[slide_index-1].ImagePositionPatient[i])**2
            for i in range(3)
        )), 3)
        for slide_index in range(1, len(ordered_dcoms))
    ]
    z_spacing = st.mode(np.array([p for p in z_positions_po if p > 0.1])).mode
    return z_spacing


def slices_to_volume(ordered_dcoms: list[FileDataset]) -> tuple[np.ndarray, float, float, float]:

    if are_slices_inverted(ordered_dcoms):
        ordered_dcoms = list(reversed(ordered_dcoms))

    ordered_slices = [d.pixel_array for d in ordered_dcoms]

    shapes = [s.shape for s in ordered_slices]
    shape_counts = Counter(shapes)
    # Get the shape that appears most frequently
    # .most_common(1) returns [((rows, cols), count)]
    most_common_shape = shape_counts.most_common(1)[0][0]

    original_count = len(ordered_slices)
    ordered_slices = [s for s in ordered_slices if s.shape == most_common_shape]
    if len(ordered_slices) < original_count:
        logger.warning(f"Dropped {original_count - len(ordered_slices)} slices with inconsistent shapes.")

    slice_list_normalized = global_normalize_pixel_data(ordered_slices)
    volume = np.stack(slice_list_normalized, axis=0).astype(np.float16)

    # Ensure volume shape is [Z, Y, X]
    #print(volume.shape)

    # Pixel spacing in-plane
    x_spacing, y_spacing = map(float, ordered_dcoms[0].PixelSpacing)
    z_spacing = calculate_z_spacing(ordered_dcoms) or 1

    return volume, x_spacing, y_spacing, z_spacing


def compute_rotation_matrix_from_iop(dcm):
    """
    Compute a rotation matrix from DICOM ImageOrientationPatient (IOP).

    Parameters:
    - image_orientation_patient: List or array of 6 floats from dcm.ImageOrientationPatient

    Returns:
    - A 3x3 numpy rotation matrix suitable for use with napari's 'rotate' parameter.
    """
    image_orientation_patient = dcm.ImageOrientationPatient

    # First 3 values: direction cosines of image rows (X)
    # Next 3 values: direction cosines of image columns (Y)
    row_cosines = np.array(image_orientation_patient[:3])
    col_cosines = np.array(image_orientation_patient[3:])

    # Compute the normal vector to the image plane (Z axis)
    slice_normal = np.cross(row_cosines, col_cosines)

    # Stack into a 3x3 rotation matrix
    rotation_matrix = np.column_stack((row_cosines, col_cosines, slice_normal))

    rotation_angles_calc = R.from_matrix(rotation_matrix)
    # 'zyx' means: apply rotation in order X (roll), then Y (pitch), then Z (yaw)
    rotation_angles = rotation_angles_calc.as_euler('zyx', degrees=True)
    return rotation_angles

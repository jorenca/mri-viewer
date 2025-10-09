from datetime import datetime
import math

import numpy as np
from scipy import stats as st
from pydicom.dataset import FileDataset


def extract_dcom_study_date(dcom):
    dcom_datetime = f'{dcom.StudyDate} {dcom.StudyTime}'
    return datetime.strptime(dcom_datetime, "%Y%m%d %H%M%S")


def extract_dcom_acquisition_date(dcom):
    dcom_datetime = f'{dcom.AcquisitionDate} {dcom.AcquisitionTime}'
    return datetime.strptime(dcom_datetime, "%Y%m%d %H%M%S")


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


def slices_to_volume(ordered_dcoms: list[FileDataset]) -> tuple[np.ndarray, float, float, float]:

    if are_slices_inverted(ordered_dcoms):
        ordered_dcoms = list(reversed(ordered_dcoms))

    ordered_slices = [d.pixel_array for d in ordered_dcoms]
    slice_list_normalized = global_normalize_pixel_data(ordered_slices)

    volume = np.stack(slice_list_normalized, axis=0).astype(np.float16)

    # Ensure volume shape is [Z, Y, X]
    #print(volume.shape)

    # Pixel spacing in-plane
    x_spacing, y_spacing = map(float, ordered_dcoms[0].PixelSpacing)

    # Z spacing from actual slice positions
    if len(ordered_dcoms) < 2:
        z_spacing = float(ordered_dcoms[0].SliceThickness)  # fallback
    else:
        z_positions_po = [
            round(math.sqrt(sum(
                abs(ordered_dcoms[slide_index].ImagePositionPatient[i] - ordered_dcoms[slide_index-1].ImagePositionPatient[i])**2
                for i in range(3)
            )), 3)
            for slide_index in range(1, len(ordered_dcoms))
        ]
        z_spacing = st.mode(np.array([p for p in z_positions_po if p > 0.1])).mode

    return volume, x_spacing, y_spacing, z_spacing


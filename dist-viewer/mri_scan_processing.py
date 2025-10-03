import os
import pydicom
import numpy as np

import SimpleITK as sitk
import napari


def load_dicom_files(directory):
    """Load all DICOM files from the specified directory and its subdirectories."""
    dicom_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith(".dcm") or '.' not in file:
                dicom_files.append(os.path.join(root, file))
    return dicom_files

def is_gd_enhanced(dicom_file):
    """Check if a DICOM file contains Gd-enhanced lesions based on pixel intensity."""
    try:
        ds = pydicom.dcmread(dicom_file)
        pixel_array = ds.pixel_array
        # Simple thresholding to detect Gd-enhanced lesions (this is a placeholder; adjust based on actual criteria)
        threshold = np.mean(pixel_array) + 3 * np.std(pixel_array)
        return np.any(pixel_array > threshold)
    except Exception as e:
        print(f"Error reading pixel data from {dicom_file}: {e}")
        return False


def scan_contains_gd_enhanced(scan_type):
    """Determine if a scan type is known to be associated with Gd-enhanced scans."""
    return "FLAIR" in scan_type or "T2" in scan_type


def get_relevant_dicom_files(directory):
    """Get DICOM files from relevant subdirectories and check for Gd-enhanced lesions."""
    relevant_files = []
    for root, subdirs, _ in os.walk(directory):
        for subdir in subdirs:
            subdir_path = os.path.join(root, subdir)
            dicom_files = load_dicom_files(subdir_path)
            if not dicom_files:
                continue

            ds = pydicom.dcmread(dicom_files[0])
            folder_description = ds.SeriesDescription if 'SeriesDescription' in ds else ''
            if not scan_contains_gd_enhanced(folder_description):
                continue
            print(f'{folder_description} (at {subdir_path}) contains images of interest')

            for dicom_file in dicom_files:
                if is_gd_enhanced(dicom_file):
                    ds_temp = pydicom.dcmread(dicom_file)
                    #shape = ds_temp.pixel_array.shape
                    #if shape not in relevant_files:
                    #    relevant_files[shape] = []
                    relevant_files.append((ds_temp, dicom_file))
    return relevant_files

#########################


SERIES_TO_ANALYZE = '3D T2 FLAIR FS Cube MS'
INPUT_MRI_FOLDER = r'DICOM\PA_00001\ST_00001'

files_old = get_relevant_dicom_files(INPUT_MRI_FOLDER)


base_images = [
    dci_and_file[0]
    for dci_and_file
    in files_old
    if dci_and_file[0].SeriesDescription == SERIES_TO_ANALYZE
]


def find_image_by_index(dci_list, index):
    return next(d for d in dci_list if d.InstanceNumber == str(index))


def global_normalize_pixel_data(image_sequence):
    global_min = min([np.min(image) for image in image_sequence])
    global_max = min([np.max(image) for image in image_sequence])

    return [
        (image - global_min) / (global_max - global_min)
        for image in image_sequence
    ]


slice_list = global_normalize_pixel_data([
    find_image_by_index(base_images, i).pixel_array
    for i in range(1, len(base_images)+1)
])


# Example shape: (Z, Y, X)
volume_np = np.stack(slice_list, axis=0).astype(np.float32)

# Create SimpleITK image
volume_sitk = sitk.GetImageFromArray(volume_np)  # ZYX order

# Set voxel spacing if known (in mm)
x_spacing, y_spacing = map(float, base_images[0].PixelSpacing)
z_spacing = float(base_images[0].SliceThickness)/2.0

#volume_sitk.SetSpacing((x_spacing, y_spacing, z_spacing))  # spacing in X, Y, Z


viewer = napari.Viewer(ndisplay=3)

viewer.add_image(
    volume_np,
    name='MRI Volume',
    colormap='gray',
    scale=[z_spacing, y_spacing, x_spacing]
)

napari.run()
from pydicom.dataset import FileDataset


def is_dcom_visualizable(dcom: FileDataset) -> bool:
    if 'ImageOrientationPatient' not in dcom:
        return False

    if dcom.ImageOrientationPatient is None:
        return False

    return True


def is_dcom_relevant(dcom: FileDataset) -> bool:

    series_name = dcom.SeriesDescription
    series_number = dcom.SeriesNumber

    return not ('locali' in series_name.lower() or 'scout' in series_name.lower())
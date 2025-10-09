from qtpy import QtWidgets, QtCore
from pydicom.dataset import FileDataset

from mri_viewer.dicom.study_loader import get_relevant_dicom_files


class DiscoveredSeries:
    def __init__(self):
        self.data: dict[int, list[FileDataset]] = dict()

    def contains(self, series_number):
        return series_number in self.data

    def add(self, series_number: int, dcom: FileDataset):

        if not self.contains(series_number):
            self.data[series_number] = []

        self.data[series_number].append(dcom)

    def get(self, series_num: int) -> list[FileDataset]:
        return self.data[series_num]

    def get_ordered(self, series_num: int, subsequence: int = 0) -> list[FileDataset]:

        sorted_dcoms = [
            d for _, d
            in sorted(
                [(d.InstanceNumber, d) for d in self.data[series_num]],
                key=lambda x: x[0]
            )
        ]

        # In case there are multiple subsequences in this series

        if 'InStackPositionNumber' not in sorted_dcoms[0]:
            return sorted_dcoms

        min_in_stack_positions = min(d.InStackPositionNumber for d in sorted_dcoms)
        sequence_start_indexes = [
            i for i, d in enumerate(sorted_dcoms)
            if d.InStackPositionNumber == min_in_stack_positions
        ]

        current_sequence_start_index = sequence_start_indexes[subsequence]
        next_sequence_start_index = sequence_start_indexes[subsequence+1] \
            if subsequence+1 < len(sequence_start_indexes) \
            else len(sorted_dcoms)

        # Filter out only the slices from the current subsequence
        return sorted_dcoms[current_sequence_start_index:next_sequence_start_index]


class FolderScanner(QtCore.QThread):
    file_found = QtCore.Signal(FileDataset)
    progress_changed = QtCore.Signal(int, int)  # current, total
    finished = QtCore.Signal()

    def __init__(self, folder_path):
        super().__init__()
        self.folder_path = folder_path

        self.discovered_series = DiscoveredSeries()

    def run(self):
        try:

            for _, dcom, process_files_count, all_files_count in get_relevant_dicom_files(self.folder_path):

                #series_name = dcom.SeriesDescription
                series_number = dcom.SeriesNumber

                process_files_count = process_files_count + 1
                self.progress_changed.emit(process_files_count, all_files_count)

                self.file_found.emit(dcom)

                self.discovered_series.add(series_number, dcom)

        finally:
            self.finished.emit()

from qtpy import QtWidgets, QtCore
from pydicom.dataset import FileDataset

from mri_viewer.dicom.study_loader import get_relevant_dicom_files


class FolderScanner(QtCore.QThread):
    file_found = QtCore.Signal(FileDataset)
    progress_changed = QtCore.Signal(int, int)  # current, total
    finished = QtCore.Signal()

    def __init__(self, folder_path):
        super().__init__()
        self.folder_path = folder_path

        self.discovered_series = dict()

    def run(self):
        try:

            for _, dcom, process_files_count, all_files_count in get_relevant_dicom_files(self.folder_path):

                #series_name = dcom.SeriesDescription
                series_number = dcom.SeriesNumber

                process_files_count = process_files_count + 1
                self.progress_changed.emit(process_files_count, all_files_count)

                if series_number not in self.discovered_series:
                    self.discovered_series[series_number] = []

                self.file_found.emit(dcom)

                self.discovered_series[series_number].append(dcom)

        finally:
            self.finished.emit()

import logging

from PyQt5.QtWidgets import QListWidget, QTextEdit, QVBoxLayout
from qtpy import QtWidgets, QtCore
from pydicom.dataset import FileDataset


from mri_viewer.dicom.filters import is_dcom_relevant, is_dcom_visualizable
from mri_viewer.dicom.data import extract_dcom_study_date, extract_dcom_acquisition_date
from mri_viewer.qt.scan_progress_dialog import ProgressDialog
from mri_viewer.qt.folder_scanner import FolderScanner, DiscoveredSeries
from mri_viewer.qt.volume_cache import VolumeCache
from mri_viewer.qt.main_panels.single_scan_view.series_list_item import SeriesListItem
from mri_viewer.qt.main_panels.single_scan_view.right_panel import RightPanel


logger = logging.getLogger(__name__)


def calculate_dcom_list_index_score(dcom: FileDataset, subsequence: int) -> float:
    return dcom.SeriesNumber + (subsequence / 100) + (0 if is_dcom_relevant(dcom) else 1000)


def create_left_panel(
    on_item_clicked_fn
) -> tuple[QVBoxLayout, QListWidget, QTextEdit]:
    left_layout = QtWidgets.QVBoxLayout()

    # Series list
    list_widget = QtWidgets.QListWidget()
    list_widget.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
    list_widget.itemClicked.connect(on_item_clicked_fn)
    left_layout.addWidget(list_widget, stretch=4)

    # Info panel (always visible)
    details_panel = QtWidgets.QTextEdit()
    details_panel.setReadOnly(True)
    details_panel.setMinimumHeight(100)
    details_panel.setText('')  # "<i>Select an item to view details</i>")
    details_panel.setStyleSheet("""
    QTextEdit {
        background: transparent;
        border: none;
    }
    """)

    # Make sure Qt sees the background as transparent
    details_panel.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
    details_panel.setAutoFillBackground(False)

    left_layout.addWidget(details_panel, stretch=1)

    return left_layout, list_widget, details_panel




class SingleScanView:
    def __init__(self, parent_widget: QtWidgets.QWidget | None = None):
        self.parent_widget = parent_widget

        self.content_layout = QtWidgets.QHBoxLayout()

        # Left side: list + info
        left_layout, list_widget, details_panel = create_left_panel(
            lambda item: self.on_item_clicked(item)
        )
        self.list_widget = list_widget
        self.details_panel = details_panel
        self.content_layout.addLayout(left_layout, stretch=2)

        self.right_panel = RightPanel(
            lambda: self.select_folder()
        )
        self.content_layout.addWidget(self.right_panel.widget, stretch=4)
        # Set placeholder as the default visible widget

        self.progress_dialog = None

        # Internal
        self.scanner_thread = None
        self.series_keys = set()

        self.discovered_series: DiscoveredSeries = DiscoveredSeries()
        self.volume_cache = VolumeCache(on_error=self.on_volume_load_error)

    def select_folder(self, folder=None) -> None:
        if not folder:
            folder = QtWidgets.QFileDialog.getExistingDirectory(
                self.parent_widget, "Select a Folder", "",
                QtWidgets.QFileDialog.ShowDirsOnly | QtWidgets.QFileDialog.DontResolveSymlinks
            )

        if not folder:
            return

        logger.info(f'Selected scan folder to open: {folder}')

        self.load_folder_contents(folder)

    def load_folder_contents(self, folder_path: str):
        self.list_widget.clear()
        self.series_keys.clear()
        self.volume_cache.clear()
        self.right_panel.show_subpanel()

        # Create and show progress dialog
        if self.progress_dialog:
            self.progress_dialog.close()
        self.progress_dialog = ProgressDialog(self.parent_widget)
        self.progress_dialog.progress_bar.setValue(0)
        self.progress_dialog.show()

        if self.scanner_thread and self.scanner_thread.isRunning():
            self.scanner_thread.terminate()

        self.scanner_thread = FolderScanner(folder_path)
        self.scanner_thread.file_found.connect(self.add_item_sorted)
        self.scanner_thread.progress_changed.connect(self.update_progress)
        self.scanner_thread.finished.connect(self.on_scan_finished)
        self.scanner_thread.start()

    def add_item_sorted(self, dcom: FileDataset):

        if not is_dcom_visualizable(dcom):
            return

        series_dcoms = self.scanner_thread.discovered_series.get(dcom.SeriesNumber)

        subsequence_number = 0 if 'InStackPositionNumber' not in dcom else len([
            d2 for d2 in series_dcoms
            if (
                dcom.InStackPositionNumber == d2.InStackPositionNumber
                and dcom.InstanceNumber != d2.InstanceNumber
            )
        ])

        key = f'{dcom.SeriesNumber} {subsequence_number}'
        if key in self.series_keys:
            return

        self.series_keys.add(key)

        widget = SeriesListItem(dcom, subsequence_number)
        list_item = QtWidgets.QListWidgetItem()
        list_item.setSizeHint(widget.sizeHint())

        # Store DICOM object in item
        list_item.setData(QtCore.Qt.UserRole, (dcom, subsequence_number))

        insert_index = self.find_insert_index(dcom, subsequence_number)
        self.list_widget.insertItem(insert_index, list_item)
        self.list_widget.setItemWidget(list_item, widget)

    def find_insert_index(self, new_dcom, subsequence_number: int):
        """Find index to insert the new item based on SeriesNumber."""
        new_dcom_score = calculate_dcom_list_index_score(new_dcom, subsequence_number)

        for i in range(self.list_widget.count()):
            item_widget = self.list_widget.item(i)
            if not item_widget:
                continue

            existing_dcom, existing_subsequence_number = item_widget.data(QtCore.Qt.UserRole)
            existing_item_score = calculate_dcom_list_index_score(existing_dcom, existing_subsequence_number)
            if new_dcom_score < existing_item_score:
                return i

        return self.list_widget.count()

    def update_progress(self, current, total):
        if self.progress_dialog:
            self.progress_dialog.progress_bar.setMaximum(total)
            self.progress_dialog.progress_bar.setValue(current)

    def on_scan_finished(self):
        self.discovered_series = self.scanner_thread.discovered_series

        if self.progress_dialog:
            self.progress_dialog.close()
        self.progress_dialog = None

    def on_item_clicked(self, item: QtWidgets.QListWidgetItem):

        self.right_panel.show_subpanel(loading_series=True)

        dcom, subsequence_number = item.data(QtCore.Qt.UserRole)
        if not dcom:
            return

        details = []

        def add(label, attr):
            value = getattr(dcom, attr, "N/A")
            details.append(f"<b>{label}:</b> {value}")

        add("Patient Name", "PatientName")
        #add("Patient ID", "PatientID")
        add("Series Description", "SeriesDescription")
        add("Study Description", "StudyDescription")
        details.append(f"<b>Study Date:</b> {extract_dcom_study_date(dcom)}")
        details.append(f"<b>Acquisition Date:</b> {extract_dcom_acquisition_date(dcom)}")
        #add("Modality", "Modality")
        add("Body Part Examined", "BodyPartExamined")
        add("Number of Images", "ImagesInAcquisition")
        add("Slice Thickness", "SliceThickness")

        html = "<br>".join(details)
        self.details_panel.setHtml(html)

        sorted_dcoms = self.discovered_series.get_ordered(dcom.SeriesNumber, subsequence_number)

        self.volume_cache.get_volume(
            sorted_dcoms,
            subsequence_number,
            self.right_panel.display_volume
        )

    def on_volume_load_error(self, error: str):
        logger.error("Encountered an error when loading volume: %s", error)

        # TODO show error instead of empty placeholder
        self.right_panel.show_subpanel()
        QtWidgets.QMessageBox.critical(self.parent_widget, "Volume Load Error", error)


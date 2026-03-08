import logging

from qtpy import QtWidgets, QtGui, QtCore
from pydicom.dataset import FileDataset

from mri_viewer.resources import resource_path
from mri_viewer.dicom.data import extract_dcom_study_date, extract_dcom_acquisition_date
from mri_viewer.dicom.filters import is_dcom_relevant, is_dcom_visualizable
from mri_viewer.qt.folder_scanner import FolderScanner, DiscoveredSeries
from mri_viewer.qt.scan_progress_dialog import ProgressDialog
from mri_viewer.qt.volume_cache import VolumeCache
from mri_viewer.qt.menu_bar import menu_bar_widget
from mri_viewer.qt.status_bar import status_bar_widget


logger = logging.getLogger(__name__)


def calculate_dcom_list_index_score(dcom: FileDataset, subsequence: int) -> float:
    return dcom.SeriesNumber + (subsequence / 100) + (0 if is_dcom_relevant(dcom) else 1000)


class SeriesListItem(QtWidgets.QWidget):
    def __init__(self, dcom, subsequence: int | None = None):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        subseries_label = f' (subsequence {subsequence+1})' if subsequence > 0 else ''
        full_label = f"{dcom.SeriesNumber}: {dcom.SeriesDescription}{subseries_label}"
        title = QtWidgets.QLabel(full_label)

        if not is_dcom_relevant(dcom):
            title.setStyleSheet("color: gray;")

        layout.addWidget(title)
        logger.info('Added [%s] to list of viewable series', full_label)


class FolderViewer(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("MRI 3D Viewer")
        self.setGeometry(100, 100, 1200, 800)

        icon = QtGui.QIcon(str(resource_path("icon.png")))
        self.setWindowIcon(icon)

        menu_bar_widget(self)

        self.setStatusBar(QtWidgets.QStatusBar())
        status_bar_widget(self.statusBar())

        # Main layout
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QtWidgets.QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.progress_dialog = None

        # Main content (list + optional image/side panel)
        content_layout = QtWidgets.QHBoxLayout()
        main_layout.addLayout(content_layout)

        # Left side: list + info
        left_layout = QtWidgets.QVBoxLayout()
        content_layout.addLayout(left_layout, stretch=2)

        # Series list
        self.list_widget = QtWidgets.QListWidget()
        self.list_widget.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        left_layout.addWidget(self.list_widget, stretch=4)

        # Info panel (always visible)
        self.details_panel = QtWidgets.QTextEdit()
        self.details_panel.setReadOnly(True)
        self.details_panel.setMinimumHeight(100)
        self.details_panel.setText('')  # "<i>Select an item to view details</i>")
        self.details_panel.setStyleSheet("""
        QTextEdit {
            background: transparent;
            border: none;
        }
        """)

        # Make sure Qt sees the background as transparent
        self.details_panel.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
        self.details_panel.setAutoFillBackground(False)

        left_layout.addWidget(self.details_panel, stretch=1)

        # Create stacked layout container for right panel
        self.right_panel = QtWidgets.QWidget()
        self.right_layout = QtWidgets.QStackedLayout(self.right_panel)

        # Placeholder widget
        self.placeholder_widget = QtWidgets.QLabel("🛈 Select a sequence on the left to view 3D image")
        self.placeholder_widget.setAlignment(QtCore.Qt.AlignCenter)
        self.placeholder_widget.setStyleSheet("color: gray; font-size: 16px;")
        self.right_layout.addWidget(self.placeholder_widget)  # index 0

        # Idle state display component (displayed when no project loaded)
        self.idle_state_widget = QtWidgets.QWidget()
        idle_state_layout = QtWidgets.QVBoxLayout(self.idle_state_widget)
        idle_state_layout.setAlignment(QtCore.Qt.AlignCenter)
        idle_state_button = QtWidgets.QPushButton("Open scan results folder")
        idle_state_button.setStyleSheet("padding: 10px 20px")
        idle_state_button.clicked.connect(lambda: self.select_folder())
        idle_state_layout.addWidget(idle_state_button)
        self.right_layout.addWidget(self.idle_state_widget)

        # 1. Loading widget
        self.loading_widget = QtWidgets.QWidget()
        loading_layout = QtWidgets.QVBoxLayout(self.loading_widget)
        loading_layout.setAlignment(QtCore.Qt.AlignCenter)

        loading_label = QtWidgets.QLabel("⏳ Loading sequence...")
        loading_label.setStyleSheet("color: gray; font-size: 16px;")
        loading_label.setAlignment(QtCore.Qt.AlignCenter)

        # Optional: endless progress bar
        spinner = QtWidgets.QProgressBar()
        spinner.setRange(0, 0)  # Infinite (busy) progress bar
        spinner.setFixedWidth(200)

        loading_layout.addWidget(loading_label)
        loading_layout.addSpacing(10)
        loading_layout.addWidget(spinner)

        # Add to stacked layout
        self.right_layout.addWidget(self.loading_widget)  # index 2

        # Import happens here for lazy initialization
        from napari.viewer import Viewer

        # Napari viewer widget (will be index 1)
        self.napari_viewer = Viewer(show=False)
        self.napari_viewer.dims.ndisplay = 3
        self.napari_viewer.camera.angles = (156, -49, 37)  # default is (0.0, 0.0, 90.0)
        self.napari_viewer.camera.zoom = 3.0

        self.napari_viewer.axes.visible = True
        self.napari_viewer.axes.colored = True         # Color X/Y/Z differently
        self.napari_viewer.axes.labels = True          # Show "X", "Y", "Z"
        self.napari_viewer.axes.dashed = False         # Use solid lines
        self.napari_viewer.axes.arrows = True          # Show arrows (napari 0.4.18+)

        qt_viewer_widget = self.napari_viewer.window.qt_viewer
        self.napari_layout = QtWidgets.QVBoxLayout()
        self.napari_container = QtWidgets.QWidget()
        self.napari_container.setLayout(self.napari_layout)
        self.napari_layout.setContentsMargins(0, 0, 0, 0)
        self.napari_layout.addWidget(qt_viewer_widget)
        self.right_layout.addWidget(self.napari_container)

        # Add to main layout
        content_layout.addWidget(self.right_panel, stretch=4)

        # Set placeholder as the default visible widget
        self.update_right_panel(idle=True)

        # Internal
        self.scanner_thread = None
        self.series_keys = set()
        self.discovered_series: DiscoveredSeries = DiscoveredSeries()

        self.volume_cache = VolumeCache(on_error=self.on_volume_load_error)

    def update_right_panel(
            self,
            idle: bool = False,
            loading_series: bool = False,
            view3d: bool = False
    ):
        if idle:
            self.right_layout.setCurrentWidget(self.idle_state_widget)
        elif loading_series:
            self.right_layout.setCurrentWidget(self.loading_widget)
        elif view3d:
            self.right_layout.setCurrentWidget(self.napari_container)
        else:
            self.right_layout.setCurrentWidget(self.placeholder_widget)

        QtWidgets.QApplication.processEvents()  # Ensure UI updates immediately

    def select_folder(self, folder=None):
        if not folder:
            folder = QtWidgets.QFileDialog.getExistingDirectory(
                self, "Select a Folder", "",
                QtWidgets.QFileDialog.ShowDirsOnly | QtWidgets.QFileDialog.DontResolveSymlinks
            )

        if folder:
            logger.info(f'Selected folder: {folder}')
            self.load_folder_contents(folder)

    def load_folder_contents(self, folder_path):
        self.list_widget.clear()
        self.series_keys.clear()
        self.update_right_panel()

        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None

        # Create and show progress dialog
        self.progress_dialog = ProgressDialog(self)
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
        # self.list_widget.addItem(QtWidgets.QListWidgetItem("(Scan complete)"))

        self.discovered_series = self.scanner_thread.discovered_series

        if self.progress_dialog:
            self.progress_dialog.close()
        self.progress_dialog = None

    def on_item_clicked(self, item: QtWidgets.QListWidgetItem):

        self.update_right_panel(loading_series=True)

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
            self.display_volume
        )

    def display_volume(self, volume, rotation_angles, spacing_scale):
        # Clear existing layers
        self.napari_viewer.layers.clear()

        camera = self.napari_viewer.camera
        saved_camera_state = {
            'angles': camera.angles,
            'zoom': camera.zoom
        }
        napari_rotate = -rotation_angles[::-1]

        self.napari_viewer.add_image(
            volume,
            colormap='gray',
            scale=spacing_scale * 0.8,  # Scale down to give axes a bit of space
            rotate=napari_rotate,  # yaw, pitch, roll
        )

        # Restore previous camera state
        camera.angles = saved_camera_state['angles']
        camera.zoom = saved_camera_state['zoom']

        self.update_right_panel(view3d=True)

    def on_volume_load_error(self, error: str):
        logger.error("Encountered an error when loading volume: %s", error)

        # TODO show error instead of empty placeholder
        self.update_right_panel()
        QtWidgets.QMessageBox.critical(self, "Volume Load Error", error)


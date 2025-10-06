from qtpy import QtWidgets, QtGui, QtCore
from napari.viewer import Viewer

from mri_viewer.dicom.data import extract_dcom_study_date, extract_dcom_acquisition_date, slices_to_volume
from mri_viewer.dicom.study_loader import is_dcom_relevant
from mri_viewer.qt.folder_scanner import FolderScanner


def calculate_dcom_list_index_score(dcom):
    return dcom.SeriesNumber + (0 if is_dcom_relevant(dcom) else 1000)


class SeriesListItem(QtWidgets.QWidget):
    def __init__(self, dcom):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        title = QtWidgets.QLabel(f"{dcom.SeriesNumber}: {dcom.SeriesDescription}")
        #patient = QtWidgets.QLabel(f"Patient: {dcom.PatientName} - Study: {dcom.StudyDescription}")

        if not is_dcom_relevant(dcom):
            title.setStyleSheet("color: gray;")
            #patient.setStyleSheet("color: gray;")

        layout.addWidget(title)
        #layout.addWidget(patient)


class FolderViewer(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("MRI 3D Viewer")
        self.setGeometry(100, 100, 1200, 800)

        # Main layout
        main_layout = QtWidgets.QVBoxLayout(self)

        # Top: Controls
        #self.select_button = QtWidgets.QPushButton("Select Folder")
        #self.select_button.clicked.connect(self.select_folder)
        #main_layout.addWidget(self.select_button)

        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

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
        self.details_panel.setText('') # "<i>Select an item to view details</i>")
        left_layout.addWidget(self.details_panel, stretch=1)

        # Right panel: embedded napari viewer
        # Create the Napari viewer (hidden initially or visible)
        self.napari_viewer = Viewer(show=False)  # or show=True depending on your preference

        # Get the Qt widget for the viewer
        qt_viewer_widget = self.napari_viewer.window.qt_viewer

        # Add it to your layout
        self.napari_container = QtWidgets.QWidget()
        self.napari_layout = QtWidgets.QVBoxLayout(self.napari_container)
        self.napari_layout.setContentsMargins(0, 0, 0, 0)
        self.napari_layout.addWidget(qt_viewer_widget)

        # Then in your main content layout:
        content_layout.addWidget(self.napari_container, stretch=4)

        # Internal
        self.scanner_thread = None
        self.series_keys = set()

    def select_folder(self, folder=None):
        if not folder:
            folder = QtWidgets.QFileDialog.getExistingDirectory(
                self, "Select a Folder", "",
                QtWidgets.QFileDialog.ShowDirsOnly | QtWidgets.QFileDialog.DontResolveSymlinks
            )

        if folder:
            print(f'Selected folder: {folder}')
            self.populate_folder_contents(folder)

    def populate_folder_contents(self, folder_path):
        self.list_widget.clear()
        self.series_keys.clear()

        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)

        if self.scanner_thread and self.scanner_thread.isRunning():
            self.scanner_thread.terminate()

        self.scanner_thread = FolderScanner(folder_path)
        self.scanner_thread.file_found.connect(self.add_item_sorted)
        self.scanner_thread.progress_changed.connect(self.update_progress)
        self.scanner_thread.finished.connect(self.on_scan_finished)
        self.scanner_thread.start()

    def add_item_sorted(self, dcom):
        key = (dcom.SeriesNumber, dcom.SeriesDescription)
        if key in self.series_keys:
            return

        self.series_keys.add(key)

        if not is_dcom_relevant(dcom):
            return

        widget = SeriesListItem(dcom)
        list_item = QtWidgets.QListWidgetItem()
        list_item.setSizeHint(widget.sizeHint())

        # Store DICOM object in item
        list_item.setData(QtCore.Qt.UserRole, dcom)

        insert_index = self.find_insert_index(dcom)
        self.list_widget.insertItem(insert_index, list_item)
        self.list_widget.setItemWidget(list_item, widget)

    def find_insert_index(self, new_dcom):
        """Find index to insert the new item based on SeriesNumber."""
        new_dcom_score = calculate_dcom_list_index_score(new_dcom)

        for i in range(self.list_widget.count()):
            item_widget = self.list_widget.item(i)
            if not item_widget:
                continue

            existing_dcom = item_widget.data(QtCore.Qt.UserRole)
            existing_item_score = calculate_dcom_list_index_score(existing_dcom)
            if new_dcom_score < existing_item_score:
                return i

        return self.list_widget.count()

    def update_progress(self, current, total):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)

    def on_scan_finished(self):
        self.progress_bar.setVisible(False)
        #self.list_widget.addItem(QtWidgets.QListWidgetItem("(Scan complete)"))

    def on_item_clicked(self, item: QtWidgets.QListWidgetItem):
        dcom = item.data(QtCore.Qt.UserRole)
        if not dcom:
            return

        details = []

        def add(label, attr):
            value = getattr(dcom, attr, "N/A")
            details.append(f"<b>{label}:</b> {value}")

        add("Patient Name", "PatientName")
        #add("Patient ID", "PatientID")
        details.append(f"<b>Study Date:</b> {extract_dcom_study_date(dcom)}")
        details.append(f"<b>Aquisition Date:</b> {extract_dcom_acquisition_date(dcom)}")
        #add("Modality", "Modality")
        #add("Series Description", "SeriesDescription")
        #add("Series Number", "SeriesNumber")
        add("Study Description", "StudyDescription")
        add("Body Part Examined", "BodyPartExamined")
        add("Number of Images", "ImagesInAcquisition")
        add("Slice Thicknes", "SliceThickness")

        html = "<br>".join(details)
        self.details_panel.setHtml(html)

        # Then show 3D image
        self.show_3d_image(dcom)

    def show_3d_image(self, dcom):
        dcoms = self.scanner_thread.discovered_series[dcom.SeriesNumber]
        #print(f'dcoms in series {dcom.SeriesNumber}: {len(dcoms)}')

        # Clear existing layers
        self.napari_viewer.layers.clear()

        sorted_dcoms = [
            d for _, d
            in sorted(
                [(d.InstanceNumber, d) for d in dcoms],
                key=lambda x: x[0]
            )
        ]

        volume, x_spacing, y_spacing, z_spacing = slices_to_volume(sorted_dcoms)

        # Add to Napari
        self.napari_viewer.add_image(
            volume,
            name=f'Series {dcom.SeriesNumber}',
            colormap='gray',
            scale=[z_spacing, y_spacing, x_spacing],
        )

        # Optionally set to 3D display mode
        self.napari_viewer.dims.ndisplay = 3

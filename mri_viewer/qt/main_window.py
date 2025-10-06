from qtpy import QtWidgets, QtGui, QtCore
from napari.viewer import Viewer

from mri_viewer.dicom.data import extract_dcom_study_date, extract_dcom_acquisition_date, slices_to_volume
from mri_viewer.dicom.study_loader import is_dcom_relevant
from mri_viewer.qt.folder_scanner import FolderScanner
from mri_viewer.qt.scan_progress_dialog import ProgressDialog


def calculate_dcom_list_index_score(dcom, subsequence: int) -> float:
    return dcom.SeriesNumber + (subsequence / 100) + (0 if is_dcom_relevant(dcom) else 1000)


class SeriesListItem(QtWidgets.QWidget):
    def __init__(self, dcom, subsequence: int | None = None):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        subseries_label = f' (subsequence {subsequence+1})' if subsequence > 0 else ''
        full_label = f"{dcom.SeriesNumber}: {dcom.SeriesDescription}{subseries_label}"
        title = QtWidgets.QLabel(full_label)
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

        # self.progress_bar = QtWidgets.QProgressBar()
        # self.progress_bar.setVisible(False)
        # main_layout.addWidget(self.progress_bar)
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
        self.details_panel.setText('') # "<i>Select an item to view details</i>")
        left_layout.addWidget(self.details_panel, stretch=1)

        # Create stacked layout container for right panel
        self.right_panel = QtWidgets.QWidget()
        self.right_layout = QtWidgets.QStackedLayout(self.right_panel)

        # Placeholder widget
        self.placeholder_widget = QtWidgets.QLabel("🛈 Select a sequence on the left to view 3D image")
        self.placeholder_widget.setAlignment(QtCore.Qt.AlignCenter)
        self.placeholder_widget.setStyleSheet("color: gray; font-size: 16px;")
        self.right_layout.addWidget(self.placeholder_widget)  # index 0

        # Napari viewer widget (will be index 1)
        self.napari_viewer = Viewer(show=False)
        self.napari_viewer.dims.ndisplay = 3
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
        self.right_layout.setCurrentWidget(self.placeholder_widget)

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

    def add_item_sorted(self, dcom):

        if not is_dcom_relevant(dcom):
            return

        series_dcoms = self.scanner_thread.discovered_series[dcom.SeriesNumber]
        if 'InStackPositionNumber' not in dcom:
            print(f'Skipping odd dcom {dcom.InstanceNumber}/{dcom.SeriesDescription}')
            return

        subsequence_number = len([
            d2 for d2 in series_dcoms
            if dcom.InStackPositionNumber == d2.InStackPositionNumber and dcom.InstanceNumber != d2.InstanceNumber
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
            existing_item_score = calculate_dcom_list_index_score(existing_dcom, subsequence_number)
            if new_dcom_score < existing_item_score:
                return i

        return self.list_widget.count()

    def update_progress(self, current, total):
        if self.progress_dialog:
            self.progress_dialog.progress_bar.setMaximum(total)
            self.progress_dialog.progress_bar.setValue(current)

    def on_scan_finished(self):
        # self.progress_bar.setVisible(False)
        # self.list_widget.addItem(QtWidgets.QListWidgetItem("(Scan complete)"))

        if self.progress_dialog:
            self.progress_dialog.close()
        self.progress_dialog = None

    def on_item_clicked(self, item: QtWidgets.QListWidgetItem):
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
        #add("Series Number", "SeriesNumber")
        add("Body Part Examined", "BodyPartExamined")
        add("Number of Images", "ImagesInAcquisition")
        add("Slice Thickness", "SliceThickness")

        html = "<br>".join(details)
        self.details_panel.setHtml(html)

        # Switch to napari viewer in the right panel
        self.right_layout.setCurrentWidget(self.napari_container)

        # Then show 3D image
        self.show_3d_image(dcom, subsequence_number)

    def show_3d_image(self, dcom, subsequence_number: int = 0):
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

        # In case there are multiple subsequences in this series
        min_in_stack_positions = min(d.InStackPositionNumber for d in sorted_dcoms)
        sequence_start_indexes = [
            i for i, d in enumerate(sorted_dcoms)
            if d.InStackPositionNumber == min_in_stack_positions
        ]

        current_sequence_start_index = sequence_start_indexes[subsequence_number]
        next_sequence_start_index = sequence_start_indexes[subsequence_number+1]\
            if subsequence_number+1 < len(sequence_start_indexes)\
            else len(sorted_dcoms)

        # Filter out only the slices from the current subsequence
        sorted_dcoms = sorted_dcoms[current_sequence_start_index:next_sequence_start_index]

        volume, x_spacing, y_spacing, z_spacing = slices_to_volume(sorted_dcoms)

        # Add to Napari
        self.napari_viewer.add_image(
            volume,
            name=f'Series {dcom.SeriesNumber}',
            colormap='gray',
            scale=[z_spacing, y_spacing, x_spacing],
        )

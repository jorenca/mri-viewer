from qtpy import QtWidgets, QtGui, QtCore
from napari.viewer import Viewer
import numpy as np

from mri_viewer.dicom.data import extract_dcom_study_date, extract_dcom_acquisition_date, slices_to_volume
from mri_viewer.dicom.study_loader import is_dcom_relevant
from mri_viewer.qt.folder_scanner import FolderScanner, DiscoveredSeries
from mri_viewer.qt.scan_progress_dialog import ProgressDialog


from scipy.spatial.transform import Rotation as R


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
    return rotation_matrix


def get_centered_rotation_and_translation(volume_shape, spacing, rotation_matrix):
    """
    Computes rotation + translation for rotating around the center of the volume.

    Args:
        volume_shape: (z, y, x) shape of the 3D volume
        spacing: (z, y, x) spacing (voxel size) from DICOM
        rotation_matrix: 3x3 numpy array from ImageOrientationPatient

    Returns:
        translate: translation vector (3,)
    """
    # Step 1: Compute the center of the volume in world space
    center_voxel = (np.array(volume_shape) - 1) / 2
    center_world = center_voxel * spacing  # voxel index * spacing

    # Step 2: Compute offset caused by rotating around origin
    rotated_center = rotation_matrix @ center_world

    # Step 3: Compute translation to keep rotated center in place
    translation = center_world - rotated_center

    return translation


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
        self.right_layout.setCurrentWidget(self.placeholder_widget)

        # Internal
        self.scanner_thread = None
        self.series_keys = set()
        self.discovered_series: DiscoveredSeries = DiscoveredSeries()
        self.displayed_dcom_sequence: list | None = None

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

        series_dcoms = self.scanner_thread.discovered_series.get(dcom.SeriesNumber)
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

        self.discovered_series = self.scanner_thread.discovered_series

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

        sorted_dcoms = self.discovered_series.get_ordered(dcom.SeriesNumber, subsequence_number)
        self.displayed_dcom_sequence = sorted_dcoms

        volume, x_spacing, y_spacing, z_spacing = slices_to_volume(sorted_dcoms)
        spacing_scale = [z_spacing, y_spacing, x_spacing]

        rotation_matrix = compute_rotation_matrix_from_iop(dcom)

        # Convert to Euler angles in degrees
        rotation_angles_calc = R.from_matrix(rotation_matrix)
        # 'zyx' means: apply rotation in order X (roll), then Y (pitch), then Z (yaw)
        rotation_angles = rotation_angles_calc.as_euler('zyx', degrees=True)

        translate = get_centered_rotation_and_translation(volume.shape, spacing_scale, rotation_matrix)

        # Add to Napari
        # Clear existing layers
        self.napari_viewer.layers.clear()

        camera = self.napari_viewer.camera
        saved_camera_state = np.array(camera.angles)
        self.napari_viewer.add_image(
            volume,
            name=f'Series {dcom.SeriesNumber}',
            colormap='gray',
            scale=spacing_scale,
            rotate=-rotation_angles[::-1],  # yaw, pitch, roll
            translate=translate
        )
        # Restore previous camera state

        camera.angles = saved_camera_state


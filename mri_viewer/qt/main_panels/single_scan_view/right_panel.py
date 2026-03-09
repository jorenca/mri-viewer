from qtpy import QtWidgets, QtCore


def create_loading_widget():
    loading_widget = QtWidgets.QWidget()
    loading_layout = QtWidgets.QVBoxLayout(loading_widget)
    loading_layout.setAlignment(QtCore.Qt.AlignCenter)

    loading_label = QtWidgets.QLabel("⏳ Loading sequence...")
    loading_label.setStyleSheet("color: gray; font-size: 16px;")
    loading_label.setAlignment(QtCore.Qt.AlignCenter)

    spinner = QtWidgets.QProgressBar()
    spinner.setRange(0, 0)  # Infinite (busy) progress bar
    spinner.setFixedWidth(200)

    loading_layout.addWidget(loading_label)
    loading_layout.addSpacing(10)
    loading_layout.addWidget(spinner)

    return loading_widget


def create_napari_viewer_widget():
    # Import happens here for lazy initialization
    from napari.viewer import Viewer

    napari_viewer = Viewer(show=False)
    napari_viewer.dims.ndisplay = 3
    napari_viewer.camera.angles = (156, -49, 37)  # default is (0.0, 0.0, 90.0)
    napari_viewer.camera.zoom = 3.0

    napari_viewer.axes.visible = True
    napari_viewer.axes.colored = True  # Color X/Y/Z differently
    napari_viewer.axes.labels = True  # Show "X", "Y", "Z"
    napari_viewer.axes.dashed = False  # Use solid lines
    napari_viewer.axes.arrows = True  # Show arrows (napari 0.4.18+)

    qt_viewer_widget = napari_viewer.window.qt_viewer
    napari_layout = QtWidgets.QVBoxLayout()
    napari_container = QtWidgets.QWidget()
    napari_container.setLayout(napari_layout)
    napari_layout.setContentsMargins(0, 0, 0, 0)
    napari_layout.addWidget(qt_viewer_widget)

    return napari_viewer, napari_container


class RightPanel:
    def __init__(
        self,
        select_folder_fn,
    ):
        # Create stacked layout container for right panel
        self.widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QStackedLayout(self.widget)

        # Placeholder widget
        self.placeholder_widget = QtWidgets.QLabel("🛈 Select a sequence on the left to view 3D image")
        self.placeholder_widget.setAlignment(QtCore.Qt.AlignCenter)
        self.placeholder_widget.setStyleSheet("color: gray; font-size: 16px;")
        self.layout.addWidget(self.placeholder_widget)  # index 0

        # Idle state display component (displayed when no project loaded)
        self.idle_state_widget = QtWidgets.QWidget()
        idle_state_layout = QtWidgets.QVBoxLayout(self.idle_state_widget)
        idle_state_layout.setAlignment(QtCore.Qt.AlignCenter)
        idle_state_button = QtWidgets.QPushButton("Open scan results folder")
        idle_state_button.setStyleSheet("padding: 10px 20px")
        idle_state_button.clicked.connect(select_folder_fn)
        idle_state_layout.addWidget(idle_state_button)
        self.layout.addWidget(self.idle_state_widget)

        # Loading widget
        self.loading_widget = create_loading_widget()
        self.layout.addWidget(self.loading_widget)  # index 2

        # Napari viewer widget (will be index 1)
        napari_viewer, napari_container = create_napari_viewer_widget()
        self.layout.addWidget(napari_container)
        self.napari_viewer = napari_viewer
        self.napari_container = napari_container

        self.show_subpanel(idle=True)

    def show_subpanel(
            self,
            idle: bool = False,
            loading_series: bool = False,
            view3d: bool = False
    ):
        if idle:
            self.layout.setCurrentWidget(self.idle_state_widget)
        elif loading_series:
            self.layout.setCurrentWidget(self.loading_widget)
        elif view3d:
            self.layout.setCurrentWidget(self.napari_container)
        else:
            self.layout.setCurrentWidget(self.placeholder_widget)

        QtWidgets.QApplication.processEvents()  # Ensure UI updates immediately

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

        self.show_subpanel(view3d=True)

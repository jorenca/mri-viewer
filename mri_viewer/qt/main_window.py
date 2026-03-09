import logging

from qtpy import QtWidgets, QtGui

from mri_viewer.resources import resource_path

from mri_viewer.qt.menu_bar import menu_bar_widget
from mri_viewer.qt.status_bar import status_bar_widget
from mri_viewer.qt.main_panels.single_scan_view.single_scan_view import SingleScanView


logger = logging.getLogger(__name__)


class FolderViewer(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("MRI 3D Viewer")
        self.setGeometry(100, 100, 1200, 800)

        icon = QtGui.QIcon(str(resource_path("icon.png")))
        self.setWindowIcon(icon)

        menu_bar_widget(self, self.begin_view_folder)

        self.setStatusBar(QtWidgets.QStatusBar())
        status_bar_widget(self.statusBar())

        # Main layout
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        self.main_layout = QtWidgets.QVBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.single_scan_view = SingleScanView(self)
        self.main_layout.addLayout(self.single_scan_view.content_layout)

        # TODO set default view...

    def begin_view_folder(self, folder=None) -> None:
        self.single_scan_view.select_folder(folder)

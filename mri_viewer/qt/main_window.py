import logging

from qtpy import QtWidgets, QtGui

from mri_viewer.resources import resource_path

from mri_viewer.qt.menu_bar import menu_bar_widget
from mri_viewer.qt.status_bar import status_bar_widget
from mri_viewer.qt.main_panels.single_scan_view.single_scan_view import SingleScanView
from mri_viewer.qt.main_panels.welcome_view.welcome_view import WelcomeView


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

        main_layout = QtWidgets.QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.switch_layout = QtWidgets.QStackedLayout(main_layout)

        self.welcome_view = WelcomeView(lambda: self.begin_view_folder())
        #self.welcome_view.add_recent('asdasd')
        self.switch_layout.addWidget(self.welcome_view.widget)

        self.single_scan_view = SingleScanView(self)
        self.switch_layout.addWidget(self.single_scan_view.widget)

        self.show_subpanel(welcome=True)

    def show_subpanel(
            self,
            welcome: bool = False,
            single_scan: bool = False
    ):
        if welcome:
            self.switch_layout.setCurrentWidget(self.welcome_view.widget)
        elif single_scan:
            self.switch_layout.setCurrentWidget(self.single_scan_view.widget)

        QtWidgets.QApplication.processEvents()  # Ensure UI updates immediately

    def begin_view_folder(self, folder=None) -> None:
        if not folder:
            folder = QtWidgets.QFileDialog.getExistingDirectory(
                self, "Select a Folder", "",
                QtWidgets.QFileDialog.ShowDirsOnly | QtWidgets.QFileDialog.DontResolveSymlinks
            )

        if not folder:
            logger.warning("No folder selected")
            return

        logger.info(f'Selected scan folder to open: {folder}')
        self.show_subpanel(single_scan=True)
        self.single_scan_view.load_folder_contents(folder)

import sys

from qtpy import QtWidgets, QtGui, QtCore
from mri_viewer.resources import resource_path

MAX_SPLASH_WINDOW_WIDTH = 600
MAX_SPLASH_WINDOW_HEIGHT = 400


if __name__ == "__main__":

    app = QtWidgets.QApplication(sys.argv)

    pixmap = QtGui.QPixmap(str(resource_path("splash.png")))
    pixmap = pixmap.scaled(
        MAX_SPLASH_WINDOW_WIDTH,
        MAX_SPLASH_WINDOW_HEIGHT,
        QtCore.Qt.KeepAspectRatio,
        QtCore.Qt.SmoothTransformation
    )

    splash = QtWidgets.QSplashScreen(
        pixmap,
        QtCore.Qt.WindowStaysOnTopHint | QtCore.Qt.FramelessWindowHint
    )
    splash.setStyleSheet("color: white; font-size: 16px;")

    splash.show()

    splash.showMessage("Loading modules...", QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter, QtCore.Qt.white)
    app.processEvents()

    # ---- heavy imports AFTER splash appears ----
    from mri_viewer.qt.main_window import FolderViewer

    splash.showMessage("Initializing window...", QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter, QtCore.Qt.white)
    app.processEvents()

    viewer = FolderViewer()

    # splash.showMessage("Starting application...", QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter, QtCore.Qt.white)
    # app.processEvents()

    viewer.show()
    splash.finish(viewer)

    viewer.raise_()
    viewer.activateWindow()
    viewer.setFocus()

    sys.exit(app.exec_())

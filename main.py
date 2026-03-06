import sys

from qtpy import QtWidgets, QtGui, QtCore


if __name__ == "__main__":

    app = QtWidgets.QApplication(sys.argv)

    # Create splash
    pixmap = QtGui.QPixmap(400, 300)
    pixmap.fill(QtGui.QColor("black"))

    # pixmap = QtGui.QPixmap("splash.png")
    splash = QtWidgets.QSplashScreen(
        pixmap,
        QtCore.Qt.WindowStaysOnTopHint | QtCore.Qt.FramelessWindowHint
    )
    splash.setStyleSheet("color: white; font-size: 18px;")

    splash.show()
    splash.showMessage("Starting MRI Viewer...",
                       QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter,
                       QtCore.Qt.white)

    app.processEvents()


    # ---- heavy imports AFTER splash appears ----
    splash.showMessage("Loading modules...", QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter, QtCore.Qt.white)
    app.processEvents()


    from mri_viewer.qt.main_window import FolderViewer


    splash.showMessage("Initializing viewer...", QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter, QtCore.Qt.white)
    app.processEvents()

    viewer = FolderViewer()

    # splash.showMessage("Starting application...", QtCore.Qt.AlignBottom | QtCore.Qt.AlignCenter, QtCore.Qt.white)
    # app.processEvents()

    viewer.show()
    splash.finish(viewer)

    viewer.raise_()
    viewer.activateWindow()
    viewer.setFocus()

    # viewer.select_folder()

    sys.exit(app.exec_())

import sys

from qtpy import QtWidgets

from mri_viewer.qt.main_window import FolderViewer


app = QtWidgets.QApplication(sys.argv)

viewer = FolderViewer()
viewer.show()

viewer.raise_()
viewer.activateWindow()
viewer.setFocus()

viewer.select_folder()


app.exec_()

sys.exit(app.exec_())

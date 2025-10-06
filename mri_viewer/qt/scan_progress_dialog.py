from qtpy import QtWidgets, QtGui, QtCore



class ProgressDialog(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Scanning...")
        self.setModal(True)  # Block interaction with parent
        self.setWindowFlags(self.windowFlags() | QtCore.Qt.CustomizeWindowHint)
        self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowCloseButtonHint)  # Disable close button

        self.layout = QtWidgets.QVBoxLayout(self)

        self.label = QtWidgets.QLabel("Scanning folder for DICOM files...")
        self.layout.addWidget(self.label)

        self.progress_bar = QtWidgets.QProgressBar(self)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.layout.addWidget(self.progress_bar)

        self.setFixedSize(400, 100)

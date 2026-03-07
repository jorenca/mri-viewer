from importlib.metadata import metadata, PackageNotFoundError

from qtpy import QtWidgets, QtGui, QtCore

from mri_viewer.resources import resource_path
from mri_viewer.qt.help import CONTACT_US_URL


def get_app_version() -> str | None:
    try:
        meta = metadata("mri_viewer")
        return meta["Version"]
    except PackageNotFoundError:
        try:
            with open("version.txt", "r", encoding="utf-8") as f:
                return f.read().strip()
        except:
            return None


def open_about_dialog(parent):
    dialog = QtWidgets.QDialog(parent)
    dialog.setWindowTitle("About")
    dialog.setMinimumWidth(400)

    layout = QtWidgets.QVBoxLayout(dialog)

    pixmap = QtGui.QPixmap(str(resource_path("splash.png")))
    image_label = QtWidgets.QLabel()
    image_label.setPixmap(pixmap.scaled(300, 200, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
    image_label.setAlignment(QtCore.Qt.AlignCenter)
    layout.addWidget(image_label)

    text = QtWidgets.QLabel(
        f"""
        <h3>Version {get_app_version() or 'unknown'}</h3>
        <p>A lightweight viewer for exploring MRI volumes in 3D.</p>

        <p>
        <a href="https://github.com/jorenca/mri-viewer">Visit the project's GitHub page.</a>
        </p>
        
        <div>
        <p>Created by Georgi Gaydarov</p>
        <p>March 2026</p>
        <p>
        <a href="{CONTACT_US_URL}">Contact the author</a>
        </p>
        </p>
        </div>
        """
    )
    text.setAlignment(QtCore.Qt.AlignCenter)
    text.setWordWrap(True)
    text.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
    text.setOpenExternalLinks(True)
    layout.addWidget(text)

    button_box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok)
    button_box.accepted.connect(dialog.accept)

    layout.addWidget(button_box)
    dialog.exec()
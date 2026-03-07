from qtpy import QtWidgets, QtCore

from mri_viewer.qt.help import FEEDBACK_FORM_URL


def status_bar_widget(statusbar):
    container = QtWidgets.QWidget()
    layout = QtWidgets.QHBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(10)

    status_label = QtWidgets.QLabel("For personal and educational use only.")
    status_label.setStyleSheet("color: red;")

    feedback_label = QtWidgets.QLabel(f'<a href="{FEEDBACK_FORM_URL}">Send feedback</a>')
    feedback_label.setTextFormat(QtCore.Qt.RichText)
    feedback_label.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
    feedback_label.setOpenExternalLinks(True)

    layout.addWidget(status_label)
    layout.addWidget(feedback_label)

    statusbar.addPermanentWidget(container)

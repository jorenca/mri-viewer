from qtpy import QtWidgets, QtCore

from mri_viewer.qt.main_panels.welcome_view.stylized_open_folder_button import StylizedOpenButton


class WelcomeView:
    def __init__(self, select_folder_fn):
        self.widget = QtWidgets.QWidget()
        horizontal_layout = QtWidgets.QHBoxLayout(self.widget)

        self.vertical_layout_widget = QtWidgets.QWidget()
        horizontal_layout.addWidget(self.vertical_layout_widget)

        self.vertical_layout = QtWidgets.QVBoxLayout(self.vertical_layout_widget)
        self.vertical_layout.setAlignment(QtCore.Qt.AlignCenter)

        open_button = StylizedOpenButton(
            "Open scan results folder",
            "Select a directory on your computer to begin analysis."
        )
        open_button.clicked.connect(select_folder_fn)
        self.vertical_layout.addWidget(open_button)

    def add_recent(self, name: str):
        open_recent_button = QtWidgets.QPushButton(f"Open recent: {name}")
        open_recent_button.setFixedWidth(420)
        open_recent_button.setStyleSheet("""
            QPushButton {
                padding: 15px;
                border: 1px solid #ccc;
                border-radius: 8px;
                background: #fdfdfd;
            }
            QPushButton:hover { background: #f0f0f0; }
        """)
        open_recent_button.clicked.connect(lambda: print(f"Opening {name}"))
        self.vertical_layout.addWidget(open_recent_button)

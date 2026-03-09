from qtpy import QtWidgets, QtCore


class WelcomeView:
    def __init__(self, select_folder_fn):
        self.widget = QtWidgets.QWidget()
        horizontal_layout = QtWidgets.QHBoxLayout(self.widget)

        self.vertical_layout_widget = QtWidgets.QWidget()
        horizontal_layout.addWidget(self.vertical_layout_widget)

        self.vertical_layout = QtWidgets.QVBoxLayout(self.vertical_layout_widget)
        self.vertical_layout.setAlignment(QtCore.Qt.AlignCenter)

        open_button = QtWidgets.QPushButton("Open scan results folder")
        open_button.setStyleSheet("padding: 30px 40px")
        open_button.clicked.connect(select_folder_fn)

        self.vertical_layout.addWidget(open_button)

    def add_recent(self, name: str):
        open_recent_button = QtWidgets.QPushButton(f"Open recent folder {name}")
        open_recent_button.setStyleSheet("padding: 30px 40px")
        open_recent_button.clicked.connect(lambda x: x)

        self.vertical_layout.addWidget(open_recent_button)


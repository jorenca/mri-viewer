from qtpy import QtWidgets, QtCore, QtGui


class StylizedOpenButton(QtWidgets.QPushButton):
    def __init__(self, title, description, parent=None):
        super().__init__(parent)

        self.setFixedWidth(420)
        self.setMinimumHeight(80)
        self.setCursor(QtCore.Qt.PointingHandCursor)

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(20, 10, 15, 10)
        layout.setSpacing(20)

        icon_label = QtWidgets.QLabel()
        icon_size = 32
        icon_label.setFixedSize(icon_size, icon_size)  # Force the label dimensions
        icon_label.setScaledContents(True)  # Make the pixmap fill the label
        icon_style = self.style().standardIcon(QtWidgets.QStyle.SP_DirOpenIcon)
        icon_label.setPixmap(icon_style.pixmap(icon_size, icon_size))
        layout.addWidget(icon_label)

        text_layout = QtWidgets.QVBoxLayout()
        text_layout.setSpacing(4)
        text_layout.setAlignment(QtCore.Qt.AlignVCenter)

        title_label = QtWidgets.QLabel(title)
        title_label.setStyleSheet("font-weight: bold; font-size: 16px; color: #222; background: transparent;")

        desc_label = QtWidgets.QLabel(description)
        desc_label.setStyleSheet("font-size: 12px; color: #555; background: transparent;")
        desc_label.setWordWrap(True)

        # Ensure the labels expand to use all horizontal space
        title_label.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)
        desc_label.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Preferred)

        text_layout.addWidget(title_label)
        text_layout.addWidget(desc_label)

        # 3. Add layout with stretch=1
        # This is the fix: stretch=1 tells this layout to take up all remaining width
        layout.addLayout(text_layout, stretch=1)

        # Note: We REMOVED layout.addStretch() from the end.
        # Keeping it was what was pushing your text to the left and "squishing" it.

        for widget in [title_label, desc_label, icon_label]:
            widget.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)

        self.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                border: 2px solid #dcdcdc;
                border-radius: 12px;
                text-align: left; /* Helps with internal alignment */
            }
            QPushButton:hover {
                background-color: #f8f9fa;
                border-color: #0078d7;
            }
            QPushButton:pressed {
                background-color: #f0f0f0;
                border-width: 1px;
            }
        """)

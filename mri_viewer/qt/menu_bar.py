import webbrowser

from qtpy import QtWidgets

#from mri_viewer.qt.main_window import FolderViewer


FEEDBACK_LINK = "https://docs.google.com/forms/d/e/1FAIpQLSdTjxnOVvt1tqdYoolY0kce4I1_mSoO0NyVtMlPIWmnFr9Wtg/viewform?usp=dialog"


def make_help_menu(parent, menubar):

    help_menu = menubar.addMenu("Help")

    # Share feedback action
    feedback_action = QtWidgets.QAction("Share feedback", parent)

    def open_feedback():
        webbrowser.open(FEEDBACK_LINK)

    feedback_action.triggered.connect(open_feedback)
    help_menu.addAction(feedback_action)

    help_menu.addSeparator()

    about_action = QtWidgets.QAction("About", parent)
    #about_action.triggered.connect(parent.select_folder)
    help_menu.addAction(about_action)


def menu_bar_widget(parent):  # FolderViewer):
    menubar = parent.menuBar()

    file_menu = menubar.addMenu("File")

    open_action = QtWidgets.QAction("Open DICOM folder", parent)
    open_action.triggered.connect(parent.select_folder)

    exit_action = QtWidgets.QAction("Exit", parent)
    exit_action.triggered.connect(parent.close)

    file_menu.addAction(open_action)
    file_menu.addSeparator()
    file_menu.addAction(exit_action)

    # Configure menu
    #configure_menu = menubar.addMenu("Configure")

    make_help_menu(parent, menubar)

    return menubar

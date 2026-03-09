from qtpy import QtWidgets

from mri_viewer.qt.help import open_feedback_window, open_contact_us_window
from mri_viewer.qt.about_window import open_about_dialog


def make_help_menu(parent: QtWidgets.QMainWindow, menubar):

    help_menu = menubar.addMenu("Help")

    contact_us_action = QtWidgets.QAction("Contact us", parent)
    contact_us_action.triggered.connect(open_contact_us_window)
    help_menu.addAction(contact_us_action)

    feedback_action = QtWidgets.QAction("Send feedback", parent)
    feedback_action.triggered.connect(open_feedback_window)
    help_menu.addAction(feedback_action)

    help_menu.addSeparator()

    about_action = QtWidgets.QAction("About", parent)
    about_action.triggered.connect(lambda: open_about_dialog(parent))
    help_menu.addAction(about_action)


def menu_bar_widget(
    window: QtWidgets.QMainWindow,
    begin_view_folder_fn,
):
    menubar = window.menuBar()

    file_menu = menubar.addMenu("File")

    open_action = QtWidgets.QAction("Open scan results folder", window)
    open_action.triggered.connect(begin_view_folder_fn)

    exit_action = QtWidgets.QAction("Exit", window)
    exit_action.triggered.connect(window.close)

    file_menu.addAction(open_action)
    file_menu.addSeparator()
    file_menu.addAction(exit_action)

    # Configure menu
    #configure_menu = menubar.addMenu("Configure")

    make_help_menu(window, menubar)

    return menubar

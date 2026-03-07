from qtpy import QtWidgets

#from mri_viewer.qt.main_window import FolderViewer
from mri_viewer.qt.help import open_feedback_window, open_contact_us_window
from mri_viewer.qt.about_window import open_about_dialog


def make_help_menu(parent, menubar):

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


def menu_bar_widget(parent):  # FolderViewer):
    menubar = parent.menuBar()

    file_menu = menubar.addMenu("File")

    open_action = QtWidgets.QAction("Open scan results folder", parent)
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

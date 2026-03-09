import logging

from qtpy import QtWidgets

from mri_viewer.dicom.filters import is_dcom_relevant


logger = logging.getLogger(__name__)


class SeriesListItem(QtWidgets.QWidget):
    def __init__(self, dcom, subsequence: int | None = None):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        subseries_label = f' (subsequence {subsequence+1})' if subsequence > 0 else ''
        full_label = f"{dcom.SeriesNumber}: {dcom.SeriesDescription}{subseries_label}"
        title = QtWidgets.QLabel(full_label)

        if not is_dcom_relevant(dcom):
            title.setStyleSheet("color: gray;")

        layout.addWidget(title)
        logger.info('Added [%s] to list of viewable series', full_label)


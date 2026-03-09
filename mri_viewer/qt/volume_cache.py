from sys import getsizeof
from collections import OrderedDict
import logging

import numpy as np
from PyQt5.QtCore import QObject, pyqtSignal, QThread

from mri_viewer.dicom.data import slices_to_volume, compute_rotation_matrix_from_iop


logger = logging.getLogger(__name__)


class VolumeLoaderWorker(QObject):
    finished = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, sorted_dcoms, subsequence):
        super().__init__()
        self.sorted_dcoms = sorted_dcoms
        self.series_number = sorted_dcoms[0].SeriesNumber
        self.series_description = self.sorted_dcoms[0].SeriesDescription
        self.subsequence = subsequence

        self.volume: np.ndarray | None = None
        self.rotation_angle: np.ndarray | None = None
        self.spacing_scale: np.ndarray | None = None

    def run(self):
        try:

            self.volume, x_spacing, y_spacing, z_spacing = slices_to_volume(self.sorted_dcoms)
            self.spacing_scale = np.array([z_spacing, y_spacing, x_spacing])
            self.rotation_angle = compute_rotation_matrix_from_iop(self.sorted_dcoms[0])

            self.finished.emit()
        except Exception as e:
            logger.exception("Failed to load volume")
            self.error.emit(str(e))


class VolumeCache:
    def __init__(self, on_error, maxsize_mb: int = 128):
        super().__init__()
        self.on_error = on_error
        self.maxsize_mb = maxsize_mb

        self.volume_load_thread = None
        self.volume_load_worker = None
        self.volume_cache: OrderedDict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = OrderedDict()

    def get_cache_key(self, series_num: int, subsequence: int, series_description: str) -> str:
        return f'{series_num}/{subsequence} {series_description}'

    def flush_old(self):
        # print(f'Current: {current_size} vs max {self.maxsize_mb}')

        def obj_size_mb(obj):
            return round(getsizeof(obj) / 1024 / 1024, 1)

        cache_total_size = sum(obj_size_mb(volume) for volume, _, _ in self.volume_cache.values())
        if cache_total_size < self.maxsize_mb:
            return

        oldest_key, _ = list(self.volume_cache.items())[0]
        oldest_volume = self.volume_cache[oldest_key][0]
        oldest_size = obj_size_mb(oldest_volume)
        logger.info(f"Freeing {oldest_size}Mb from memory for old volume [{oldest_key}] (cache size {cache_total_size}Mb exceeds the {self.maxsize_mb}Mb limit)")

        del self.volume_cache[oldest_key]
        self.flush_old()

    def get_volume(self, sorted_dcoms, subsequence_number: int, on_complete) -> None:
        dcom = sorted_dcoms[0]

        # Save the selected sequence
        cache_key = self.get_cache_key(dcom.SeriesNumber, subsequence_number, dcom.SeriesDescription)
        if cache_key in self.volume_cache:
            # print('cache hit', cache_key)
            volume, rotation_angles, spacing_scale = self.volume_cache[cache_key]
            on_complete(volume, rotation_angles, spacing_scale)
            return

        # print('cache miss', cache_key)
        self.start_load_thread(sorted_dcoms, subsequence_number, on_complete)

    def start_load_thread(self, sorted_dcoms, subsequence_number: int, on_complete):

        self.volume_load_thread = QThread()
        self.volume_load_worker = VolumeLoaderWorker(sorted_dcoms, subsequence_number)
        self.volume_load_worker.moveToThread(self.volume_load_thread)

        self.volume_load_thread.started.connect(self.volume_load_worker.run)
        self.volume_load_worker.finished.connect(self.on_volume_loaded(on_complete))
        self.volume_load_worker.error.connect(self.on_error)
        self.volume_load_worker.finished.connect(self.volume_load_thread.quit)
        self.volume_load_worker.finished.connect(self.volume_load_worker.deleteLater)
        self.volume_load_thread.finished.connect(self.volume_load_thread.deleteLater)

        self.volume_load_thread.start()

    def on_volume_loaded(self, on_complete):
        def on_complete_fn():

            cache_key = self.get_cache_key(
                self.volume_load_worker.series_number,
                self.volume_load_worker.subsequence,
                self.volume_load_worker.series_description
            )
            self.volume_cache[cache_key] = (
                self.volume_load_worker.volume,
                self.volume_load_worker.rotation_angle,
                self.volume_load_worker.spacing_scale
            )

            on_complete(
                volume=self.volume_load_worker.volume,
                rotation_angles=self.volume_load_worker.rotation_angle,
                spacing_scale=self.volume_load_worker.spacing_scale
            )

            self.flush_old()

        return on_complete_fn

    def clear(self):
        self.volume_cache.clear()

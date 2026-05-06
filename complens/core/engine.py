from PySide6.QtCore import QObject, Signal, QThread, QTimer
import numpy as np
import cv2
from .shape import smooth_image, quantize_image, process_shape
from .energy import process_energy
from .notan import process_notan
from .edges import process_edges

MAX_PROCESSING_SIZE = 800


class _Worker(QThread):
    finished = Signal(np.ndarray)

    def __init__(self, task_func):
        super().__init__()
        self._task_func = task_func

    def run(self):
        try:
            result = self._task_func()
            if result is not None:
                self.finished.emit(result)
        except Exception as e:
            print(f"[Engine] Processing error: {e}")


class ProcessingEngine(QObject):
    result_ready = Signal(object)  # 使用 object 以允許傳遞 None
    image_cleared = Signal()

    def __init__(self, store):
        super().__init__()
        self.store = store
        self.original_image = None
        self._work_image = None
        self._worker = None

        self._debounce = QTimer()
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(150)
        self._debounce.timeout.connect(self._do_process)

        self.store.state_changed.connect(self._on_state_changed)

    def set_image(self, img: np.ndarray):
        self.original_image = img
        self._work_image = self._downscale(img)
        self._do_process()

    def clear_image(self):
        self._cancel_worker()
        self.original_image = None
        self._work_image = None
        self.image_cleared.emit()

    def _downscale(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        if max(h, w) <= MAX_PROCESSING_SIZE:
            return img.copy()
        scale = MAX_PROCESSING_SIZE / max(h, w)
        new_w, new_h = int(w * scale), int(h * scale)
        return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

    def _on_state_changed(self, changed_keys):
        """只有當改動的 key 會影響到啟用中的區塊時，才觸發重新處理。"""
        if self._work_image is None:
            return

        should_process = False
        for key in changed_keys:
            # 順序改變或啟用狀態改變 → 一定要重新處理
            if key == "block_order" or key.endswith("_enabled"):
                should_process = True
                break
            # 參數改變 → 檢查該區塊是否啟用
            for block_id in ["shape", "notan", "edges", "energy"]:
                if key.startswith(f"{block_id}_"):
                    if self.store.get(f"{block_id}_enabled", False):
                        should_process = True
                    break
            if should_process:
                break

        if should_process:
            self._debounce.start()

    def _cancel_worker(self):
        if self._worker is not None and self._worker.isRunning():
            self._worker.finished.disconnect()
            self._worker.quit()
            self._worker.wait(500)

    def _do_process(self):
        if self._work_image is None:
            return
        self._cancel_worker()

        block_order = self.store.get("block_order", ["shape", "notan", "edges", "energy"])
        
        params = {
            "shape_enabled": self.store.get("shape_enabled", True),
            "shape_clusters": self.store.get("shape_clusters", 5),
            "shape_smoothing": self.store.get("shape_smoothing", 10),
            "shape_complementary": self.store.get("shape_complementary", 0.0),
            
            "notan_enabled": self.store.get("notan_enabled", False),
            "notan_threshold": self.store.get("notan_threshold", 127),
            "notan_ratio": self.store.get("notan_ratio", 1.0),
            
            "edges_enabled": self.store.get("edges_enabled", False),
            "edges_sensitivity": self.store.get("edges_sensitivity", 150),
            "edges_thickness": self.store.get("edges_thickness", 1.0),
            
            "energy_enabled": self.store.get("energy_enabled", False),
            "energy_sensitivity": self.store.get("energy_sensitivity", 1.0),
            "energy_blur": self.store.get("energy_blur", 25),
        }
        
        work_img = self._work_image

        def _task():
            result = work_img.copy()
            for block_id in block_order:
                if not params.get(f"{block_id}_enabled", False):
                    continue
                
                if block_id == "shape":
                    result = process_shape(
                        result,
                        clusters=params["shape_clusters"],
                        smoothing=params["shape_smoothing"],
                        complementary=params["shape_complementary"]
                    )
                elif block_id == "notan":
                    result = process_notan(
                        result,
                        threshold=params["notan_threshold"],
                        ratio=params["notan_ratio"]
                    )
                elif block_id == "edges":
                    result = process_edges(
                        result,
                        sensitivity=params["edges_sensitivity"],
                        thickness=params["edges_thickness"]
                    )
                # elif block_id == "energy":
                #     result = process_energy(
                #         result,
                #         sensitivity=params["energy_sensitivity"],
                #         blur_radius=params["energy_blur"],
                #     )
            return result

        self._worker = _Worker(_task)
        self._worker.finished.connect(self._on_worker_done)
        self._worker.start()

    def _on_worker_done(self, result: np.ndarray):
        self.result_ready.emit(result)

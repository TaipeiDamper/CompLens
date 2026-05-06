import cv2
import numpy as np
from PySide6.QtCore import QObject, Signal, QThread, QTimer
from .shape import process_shape
from .notan import process_notan
from .edges import process_edges
from .blur import process_blur
from .false_color import process_false_color
from .zebra import process_zebra
from .overlay import process_overlay

MAX_PROCESSING_SIZE = 800

class _Worker(QThread):
    finished = Signal(object)
    colors_ready = Signal(np.ndarray, np.ndarray) 

    def __init__(self, task):
        super().__init__()
        self.task = task

    def run(self):
        result = self.task(self.colors_ready)
        self.finished.emit(result)

class ProcessingEngine(QObject):
    result_ready = Signal(object)
    image_cleared = Signal()
    colors_updated = Signal(np.ndarray, np.ndarray) 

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
        if self._work_image is None:
            return
        should_process = False
        for key in changed_keys:
            if key == "block_order" or key.endswith("_enabled"):
                should_process = True
                break
            for block_id in ["shape", "notan", "edges", "blur", "false_color", "zebra", "overlay"]:
                if key.startswith(f"{block_id}_"):
                    if self.store.get(f"{block_id}_enabled", False):
                        should_process = True
                    break
            if should_process: break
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

        block_order = self.store.get("block_order", ["shape", "notan", "false_color", "edges", "blur", "zebra", "overlay"])
        params = {
            "shape_enabled": self.store.get("shape_enabled", True),
            "shape_clusters": self.store.get("shape_clusters", 5),
            "shape_smoothing": self.store.get("shape_smoothing", 10),
            "shape_complementary": self.store.get("shape_complementary", 0.0),
            "shape_ratio": self.store.get("shape_ratio", 1.0),
            
            "notan_enabled": self.store.get("notan_enabled", False),
            "notan_threshold": self.store.get("notan_threshold", 127),
            "notan_levels": self.store.get("notan_levels", 3),
            "notan_ratio": self.store.get("notan_ratio", 0.5),
            
            "edges_enabled": self.store.get("edges_enabled", False),
            "edges_sensitivity": self.store.get("edges_sensitivity", 150),
            "edges_thickness": self.store.get("edges_thickness", 1.0),

            "blur_enabled": self.store.get("blur_enabled", False),
            "blur_intensity": self.store.get("blur_intensity", 20),
            
            "false_color_enabled": self.store.get("false_color_enabled", False),
            "zebra_enabled": self.store.get("zebra_enabled", False),
            "zebra_threshold": self.store.get("zebra_threshold", 235),
            "overlay_enabled": self.store.get("overlay_enabled", False),
            "overlay_type": self.store.get("overlay_type", 0),
        }
        
        work_img = self._work_image

        def _task(colors_signal):
            result = work_img.copy()
            for block_id in block_order:
                if not params.get(f"{block_id}_enabled", False):
                    continue
                
                if block_id == "shape":
                    shape_res, centers, props = process_shape(
                        work_img,
                        clusters=params["shape_clusters"],
                        smoothing=params["shape_smoothing"],
                        complementary=params["shape_complementary"]
                    )
                    ratio = params["shape_ratio"]
                    result = cv2.addWeighted(work_img, 1.0 - ratio, shape_res, ratio, 0)
                    colors_signal.emit(centers, props)
                
                elif block_id == "notan":
                    notan_res = process_notan(
                        work_img,
                        threshold=params["notan_threshold"],
                        ratio=params["notan_ratio"],
                        levels=params["notan_levels"]
                    )
                    ratio = params["notan_ratio"]
                    result = cv2.addWeighted(result, 1.0 - ratio, notan_res, ratio, 0)
                
                elif block_id == "false_color":
                    result = process_false_color(result)
                
                elif block_id == "edges":
                    result = process_edges(
                        result,
                        sensitivity=params["edges_sensitivity"],
                        thickness=params["edges_thickness"]
                    )
                    
                elif block_id == "blur":
                    result = process_blur(result, intensity=params["blur_intensity"])
                    
                elif block_id == "zebra":
                    result = process_zebra(result, threshold=params["zebra_threshold"])
                    
                elif block_id == "overlay":
                    result = process_overlay(result, overlay_type=params["overlay_type"])
                    
            return result

        self._worker = _Worker(_task)
        self._worker.colors_ready.connect(self.colors_updated.emit)
        self._worker.finished.connect(self._on_worker_done)
        self._worker.start()

    def _on_worker_done(self, result: np.ndarray):
        self.result_ready.emit(result)

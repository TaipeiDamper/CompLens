import numpy as np
from PySide6.QtWidgets import QApplication
from .qt_image import qimage_to_numpy

def get_image_from_clipboard() -> np.ndarray | None:
    clipboard = QApplication.clipboard()
    mime_data = clipboard.mimeData()
    if mime_data.hasImage():
        qimage = clipboard.image()
        if not qimage.isNull():
            return qimage_to_numpy(qimage)
    return None

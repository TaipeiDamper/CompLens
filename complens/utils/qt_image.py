import cv2
import numpy as np
from PySide6.QtGui import QImage, QPixmap

def bgr_to_qimage(image: np.ndarray) -> QImage:
    if image is None:
        return QImage()
    rgb = np.ascontiguousarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    h, w, _ = rgb.shape
    return QImage(rgb.data, w, h, rgb.strides[0], QImage.Format.Format_RGB888)

def numpy_to_pixmap(image: np.ndarray) -> QPixmap:
    """將 NumPy BGR 影像轉換為 QPixmap。"""
    if image is None:
        return QPixmap()
    qimg = bgr_to_qimage(image)
    return QPixmap.fromImage(qimg)

def qimage_to_numpy(qimage: QImage) -> np.ndarray:
    if qimage.isNull():
        return None
    qimage = qimage.convertToFormat(QImage.Format.Format_RGB888)
    w, h = qimage.width(), qimage.height()
    ptr = qimage.constBits()
    bpl = qimage.bytesPerLine()
    arr = np.frombuffer(ptr, np.uint8).reshape((h, bpl))
    arr = arr[:, :w * 3].reshape((h, w, 3))
    return cv2.cvtColor(arr.copy(), cv2.COLOR_RGB2BGR)

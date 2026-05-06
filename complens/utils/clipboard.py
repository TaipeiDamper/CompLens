import cv2
import numpy as np
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage

def get_clipboard_image():
    """從剪貼簿獲取圖片並轉為 OpenCV BGR 格式。"""
    clipboard = QApplication.clipboard()
    mime_data = clipboard.mimeData()

    if mime_data.hasImage():
        q_image = clipboard.image()
        if q_image.isNull():
            return None
        
        # 轉為 RGBA8888 確保格式統一
        q_image = q_image.convertToFormat(QImage.Format_RGBA8888)
        width = q_image.width()
        height = q_image.height()
        
        ptr = q_image.bits()
        # 建立 numpy 陣列
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape((height, width, 4))
        # RGBA -> BGR
        return cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
    
    return None

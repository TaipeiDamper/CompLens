import cv2
import numpy as np

def process_false_color(img: np.ndarray) -> np.ndarray:
    """
    偽色彩 (False Color)：將明度對應到特定色彩，用來快速檢視曝光分佈。
    使用 Turbo 色圖，從藍（暗）到紅（亮）。
    """
    if img is None:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # COLORMAP_TURBO 是對人眼非常直覺的偽色彩映射
    return cv2.applyColorMap(gray, cv2.COLORMAP_TURBO)

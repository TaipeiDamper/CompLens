import cv2
import numpy as np

def process_notan(img: np.ndarray, threshold: int = 127, ratio: float = 1.0) -> np.ndarray:
    """
    支援比例混合的二值化處理。
    ratio: 0.0 (原圖) ~ 1.0 (完全黑白)
    """
    if img is None:
        return None
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
    
    if ratio >= 1.0:
        return binary_bgr
    if ratio <= 0.0:
        return img
    
    # 比例混合
    result = cv2.addWeighted(img, 1.0 - ratio, binary_bgr, ratio, 0)
    return result

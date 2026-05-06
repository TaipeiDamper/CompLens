import cv2
import numpy as np

def process_notan(img: np.ndarray, threshold: int = 127, ratio: float = 1.0, levels: int = 2) -> np.ndarray:
    """
    支援多階層的明度研究 (Value Study)。
    threshold 現在會影響多階層模式下的明暗分佈。
    """
    if img is None:
        return None
    
    # 1. 轉為灰階
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    
    # 2. 套用閥值偏移 (Threshold Offset)
    # 將 127 定義為中點，偏移量為 (127 - threshold)
    # 這樣當滑桿往右拉(值變大)，offset 變負值，畫面變暗 -> 更多區塊進入黑階
    offset = 127 - threshold
    gray = np.clip(gray + offset, 0, 255)

    if levels <= 2:
        # 傳統二值化
        _, result_gray = cv2.threshold(gray.astype(np.uint8), 127, 255, cv2.THRESH_BINARY)
    else:
        # 多階層量化
        levels = max(2, min(levels, 10))
        # 計算階層間隔
        step = 255 / (levels - 1)
        # 量化運算
        result_gray = (np.round(gray / step) * step).astype(np.uint8)
    
    # 3. 轉回 BGR 格式
    result_bgr = cv2.cvtColor(result_gray, cv2.COLOR_GRAY2BGR)
    
    # 4. 依照比例與底圖混合
    if ratio < 1.0:
        return cv2.addWeighted(img, 1.0 - ratio, result_bgr, ratio, 0)
    
    return result_bgr

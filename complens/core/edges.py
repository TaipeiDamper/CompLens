import cv2
import numpy as np

def process_edges(img: np.ndarray, sensitivity: int = 100, thickness: float = 1.0) -> np.ndarray:
    """
    優化後的邊緣提取：支援 0.0 ~ 3.0 的平滑過度。
    """
    if img is None or thickness <= 0:
        return img
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    
    t2 = max(50, 255 - sensitivity)
    t1 = t2 // 2
    edges = cv2.Canny(blurred, t1, t2)
    
    # 使用模糊來達成平滑的粗細感
    if thickness > 1.0:
        # 實質加粗
        k_size = int(thickness) * 2 - 1
        if k_size >= 3:
            kernel = np.ones((k_size, k_size), np.uint8)
            edges = cv2.dilate(edges, kernel, iterations=1)
    
    # 透過模糊與權重達成「亞像素」級別的粗細感
    soft_edges = cv2.GaussianBlur(edges.astype(np.float32), (3, 3), 0)
    # 強度縮放
    intensity = min(1.0, thickness)
    mask = 255 - (soft_edges * intensity)
    mask = np.clip(mask, 0, 255).astype(np.uint8)
    
    mask_3ch = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    
    # 正片疊底
    img_f = img.astype(np.float32)
    mask_f = mask_3ch.astype(np.float32) / 255.0
    result = img_f * mask_f
    
    return result.astype(np.uint8)

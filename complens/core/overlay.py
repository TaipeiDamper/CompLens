import cv2
import numpy as np

def process_overlay(img: np.ndarray, overlay_type: int = 0) -> np.ndarray:
    """
    構圖輔助線 (Composition Overlays)。
    overlay_type: 0=三分法, 1=黃金比例(簡易), 2=十字置中
    """
    if img is None:
        return None
        
    result = img.copy()
    h, w = img.shape[:2]
    color = (255, 255, 255) # 白色半透明線條
    thickness = max(1, min(h, w) // 400)
    
    if overlay_type == 0:
        # 三分法
        cv2.line(result, (w//3, 0), (w//3, h), color, thickness)
        cv2.line(result, (2*w//3, 0), (2*w//3, h), color, thickness)
        cv2.line(result, (0, h//3), (w, h//3), color, thickness)
        cv2.line(result, (0, 2*h//3), (w, 2*h//3), color, thickness)
    elif overlay_type == 1:
        # 黃金比例 (Phi Grid, 大約 1:1.618:1)
        # 即 0.382 和 0.618 位置
        x1, x2 = int(w * 0.382), int(w * 0.618)
        y1, y2 = int(h * 0.382), int(h * 0.618)
        cv2.line(result, (x1, 0), (x1, h), color, thickness)
        cv2.line(result, (x2, 0), (x2, h), color, thickness)
        cv2.line(result, (0, y1), (w, y1), color, thickness)
        cv2.line(result, (0, y2), (w, y2), color, thickness)
    elif overlay_type == 2:
        # 十字置中
        cv2.line(result, (w//2, 0), (w//2, h), color, thickness)
        cv2.line(result, (0, h//2), (w, h//2), color, thickness)
        
    # 混合原圖，讓線條變半透明
    return cv2.addWeighted(img, 0.6, result, 0.4, 0)

import cv2
import numpy as np

def process_energy(img: np.ndarray, sensitivity: float = 1.0, blur_radius: int = 25) -> np.ndarray:
    if img is None:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 計算梯度 (能量)
    grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    mag = cv2.magnitude(grad_x, grad_y)
    
    # 正規化與靈敏度調整
    mag = np.uint8(np.clip(mag * sensitivity, 0, 255))
    
    # 讓能量「暈開」變成熱點圖
    blur_ksize = blur_radius * 2 + 1
    heatmap = cv2.GaussianBlur(mag, (blur_ksize, blur_ksize), 0)
    
    return cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

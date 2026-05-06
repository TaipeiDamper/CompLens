import cv2
import numpy as np

def process_blur(img: np.ndarray, intensity: int = 20) -> np.ndarray:
    """
    大模糊 (The Squint Test)：模擬瞇眼看的效果，破壞細節保留大氣氛。
    """
    if img is None or intensity <= 0:
        return img
    
    # 強度轉換為奇數的核大小
    ksize = (intensity * 2) + 1
    return cv2.GaussianBlur(img, (ksize, ksize), 0)

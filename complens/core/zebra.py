import cv2
import numpy as np

def process_zebra(img: np.ndarray, threshold: int = 235) -> np.ndarray:
    """
    高光柔焦 (Bloom)：提取超過閥值的高光區域，進行大範圍模糊後疊加回原圖，產生發光感。
    (內部名稱保留為 zebra 以相容舊設定，但實際效果已改為 Bloom)
    """
    if img is None:
        return None
        
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    
    # 提取高光區域
    highlights = cv2.bitwise_and(img, img, mask=mask)
    
    # 進行大範圍模糊 (Bloom 半徑)
    h, w = img.shape[:2]
    blur_size = max(11, w // 20)
    if blur_size % 2 == 0: 
        blur_size += 1
        
    blurred_highlights = cv2.GaussianBlur(highlights, (blur_size, blur_size), 0)
    
    # 將柔化後的高光「疊加 (Additive Blend)」回原圖
    # cv2.add 會自動將超過 255 的值截斷在 255，完美模擬光線的物理疊加
    result = cv2.add(img, blurred_highlights)
    
    return result

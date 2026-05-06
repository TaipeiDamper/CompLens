import cv2
import numpy as np


def smooth_image(img: np.ndarray, smoothing: int = 10) -> np.ndarray:
    if img is None:
        return None
    sigma_color = max(10, smoothing * 8)
    sigma_space = max(5, smoothing * 2)
    smoothed = cv2.bilateralFilter(img, d=9, sigmaColor=sigma_color, sigmaSpace=sigma_space)
    if smoothing > 12:
        smoothed = cv2.bilateralFilter(smoothed, d=9, sigmaColor=sigma_color, sigmaSpace=sigma_space)
    return smoothed


def quantize_image(smoothed: np.ndarray, clusters: int = 5, complementary_intensity: float = 0.0) -> np.ndarray:
    """
    進化後的色塊化：
    1. 使用 Hue Shift (色相偏移) 代替 Blending，避免變灰。
    2. 強化暗部 Ambient 感。
    3. 在強對比邊緣產生色彩震盪 (Color Vibration)。
    """
    if smoothed is None:
        return None

    h, w = smoothed.shape[:2]
    total_pixels = h * w
    clusters = max(2, min(clusters, 20))
    flat = smoothed.reshape((-1, 3)).astype(np.float32)

    sample_count = min(3000, total_pixels)
    indices = np.random.choice(total_pixels, sample_count, replace=False)
    sampled = flat[indices]

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    _, _, centers = cv2.kmeans(
        sampled, clusters, None, criteria, 3, cv2.KMEANS_PP_CENTERS
    )
    
    res_centers = np.uint8(centers)
    result = res_centers[np.zeros(total_pixels, dtype=np.int32)].reshape(smoothed.shape) # 佔位

    # 手動查表賦值
    labels = np.zeros(total_pixels, dtype=np.int32)
    min_dist = np.full(total_pixels, np.inf, dtype=np.float32)
    centers_f = centers.astype(np.float32)
    for i in range(clusters):
        d = np.sum((flat - centers_f[i]) ** 2, axis=1)
        mask = d < min_dist
        min_dist[mask] = d[mask]
        labels[mask] = i
    result = res_centers[labels].reshape(smoothed.shape)

    if complementary_intensity > 0:
        # 轉到 HLS 空間進行色彩操作
        hls = cv2.cvtColor(result, cv2.COLOR_BGR2HLS).astype(np.float32)
        
        # A. 偵測明度與邊緣
        l_channel = hls[:, :, 1] / 255.0
        # 偵測強對比邊緣
        grad_x = cv2.Sobel(l_channel, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(l_channel, cv2.CV_32F, 0, 1, ksize=3)
        edge_mag = cv2.magnitude(grad_x, grad_y)
        edge_mag = cv2.GaussianBlur(edge_mag, (5, 5), 0)
        edge_mag = np.clip(edge_mag * 5.0, 0, 1.0) # 強化邊緣感

        # B. 建立混合遮罩
        # 1. 陰影遮罩 (Ambient 效果)
        shadow_mask = (1.0 - l_channel) ** 2
        
        # 2. 總合效果遮罩 (邊緣 + 陰影)
        effect_mask = np.maximum(shadow_mask * 0.7, edge_mag) * complementary_intensity

        # C. 進行色彩偏移 (Hue Shift)
        # 色相 (H) 範圍是 0-180，偏移 90 代表互補方向
        hls[:, :, 0] = (hls[:, :, 0] + 90 * effect_mask) % 180
        
        # D. 增加飽和度 (S) 避免變灰，並輕微提亮暗部 (L) 增加 Ambient 感
        hls[:, :, 2] = np.clip(hls[:, :, 2] * (1.0 + effect_mask * 0.5), 0, 255)
        hls[:, :, 1] = np.clip(hls[:, :, 1] + effect_mask * 20, 0, 255)

        result = cv2.cvtColor(hls.astype(np.uint8), cv2.COLOR_HLS2BGR)

    return result


def process_shape(img: np.ndarray, clusters: int = 5, smoothing: int = 10, complementary: float = 0.0) -> np.ndarray:
    smoothed = smooth_image(img, smoothing)
    return quantize_image(smoothed, clusters, complementary)

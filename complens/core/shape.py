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


def quantize_image_with_centers(smoothed: np.ndarray, clusters: int = 5, complementary_intensity: float = 0.0) -> tuple:
    """回傳結果影像、中心色列表與每個顏色的佔比。"""
    if smoothed is None: return None, None, None
    h, w = smoothed.shape[:2]
    total_pixels = h * w
    clusters = max(2, min(clusters, 20))
    flat = smoothed.reshape((-1, 3)).astype(np.float32)
    
    sample_count = min(3000, total_pixels)
    indices = np.random.choice(total_pixels, sample_count, replace=False)
    sampled = flat[indices]
    
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    _, _, centers = cv2.kmeans(sampled, clusters, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    res_centers = np.uint8(centers)
    
    # 查表賦值
    labels = np.zeros(total_pixels, dtype=np.int32)
    min_dist = np.full(total_pixels, np.inf, dtype=np.float32)
    centers_f = centers.astype(np.float32)
    for i in range(clusters):
        d = np.sum((flat - centers_f[i]) ** 2, axis=1)
        mask = d < min_dist
        min_dist[mask] = d[mask]
        labels[mask] = i
    
    # 計算每個顏色的面積佔比
    unique, counts = np.unique(labels, return_counts=True)
    proportions = np.zeros(clusters, dtype=np.float32)
    for u, c in zip(unique, counts):
        if u < clusters:
            proportions[u] = c / total_pixels

    result = res_centers[labels].reshape(smoothed.shape)

    if complementary_intensity > 0:
        hls = cv2.cvtColor(result, cv2.COLOR_BGR2HLS).astype(np.float32)
        l_channel = hls[:, :, 1] / 255.0
        grad_x = cv2.Sobel(l_channel, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(l_channel, cv2.CV_32F, 0, 1, ksize=3)
        edge_mag = cv2.magnitude(grad_x, grad_y)
        edge_mag = cv2.GaussianBlur(edge_mag, (5, 5), 0)
        edge_mag = np.clip(edge_mag * 5.0, 0, 1.0)
        shadow_mask = (1.0 - l_channel) ** 2
        effect_mask = np.maximum(shadow_mask * 0.7, edge_mag) * complementary_intensity
        hls[:, :, 0] = (hls[:, :, 0] + 90 * effect_mask) % 180
        hls[:, :, 2] = np.clip(hls[:, :, 2] * (1.0 + effect_mask * 0.5), 0, 255)
        hls[:, :, 1] = np.clip(hls[:, :, 1] + effect_mask * 20, 0, 255)
        result = cv2.cvtColor(hls.astype(np.uint8), cv2.COLOR_HLS2BGR)

    return result, res_centers, proportions


def process_shape(img: np.ndarray, clusters: int = 5, smoothing: int = 10, complementary: float = 0.0) -> tuple:
    smoothed = smooth_image(img, smoothing)
    return quantize_image_with_centers(smoothed, clusters, complementary)

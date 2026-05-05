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
    優化後的色塊化：僅在「色塊交界處」引入互補色震盪，避免整體變灰。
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
    centers_f = centers.astype(np.float32)

    labels = np.zeros(total_pixels, dtype=np.int32)
    min_dist = np.full(total_pixels, np.inf, dtype=np.float32)

    for i in range(clusters):
        d = np.sum((flat - centers_f[i]) ** 2, axis=1)
        mask = d < min_dist
        min_dist[mask] = d[mask]
        labels[mask] = i

    res_centers = np.uint8(centers)
    result = res_centers[labels].reshape(smoothed.shape)

    # 處理相反色震盪 (Complementary Vibration)
    if complementary_intensity > 0:
        # 1. 用「顏色梯度」而非「標籤梯度」偵測邊緣
        #    這樣只有「顏色差異大」的交界才會被偵測到
        gray_result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY).astype(np.float32)
        grad_x = cv2.Sobel(gray_result, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray_result, cv2.CV_32F, 0, 1, ksize=3)
        edge_mag = cv2.magnitude(grad_x, grad_y)

        # 2. 門檻過濾：只保留「顯著」的邊緣
        #    計算非零梯度的中位數作為自適應門檻
        nonzero = edge_mag[edge_mag > 0]
        if nonzero.size > 0:
            threshold = np.percentile(nonzero, 50)
            edge_mag[edge_mag < threshold] = 0
        
        # 3. 平滑邊緣遮罩，製造自然過渡
        edge_mask = cv2.GaussianBlur(edge_mag, (7, 7), 0)

        # 4. 正規化到 0~1
        max_val = edge_mask.max()
        if max_val > 0:
            edge_mask = edge_mask / max_val

        # 5. 計算互補色
        comp_centers = 255 - res_centers
        comp_result = comp_centers[labels].reshape(smoothed.shape)

        # 6. 僅在高對比度邊緣處混合
        alpha = np.expand_dims(edge_mask, axis=-1) * complementary_intensity
        result_f = result.astype(np.float32) * (1.0 - alpha) + comp_result.astype(np.float32) * alpha
        result = result_f.astype(np.uint8)

    return result


def process_shape(img: np.ndarray, clusters: int = 5, smoothing: int = 10, complementary: float = 0.0) -> np.ndarray:
    smoothed = smooth_image(img, smoothing)
    return quantize_image(smoothed, clusters, complementary)

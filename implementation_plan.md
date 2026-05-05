# CompLens (構圖透鏡) 開發藍圖 & 移植指南
本文件定義了新專案 **CompLens** 的架構規格、核心邏輯以及從 **ValueLens** 移植的最佳實踐。

## 1. 專案願景 (Project Vision)
CompLens 是一個專為畫家設計的「構圖輔助工具」。它透過將影像「形狀化（Posterization）」與「重心化（Saliency）」來幫助創作者檢查畫面的圖形美感與視覺節奏。

---

## 2. 專案架構 (Module Structure)
```text
CompLens/
├── complens/
│   ├── core/
│   │   ├── engine.py       # 整合調度引擎
│   │   ├── shape.py        # ShapeEngine (PosterLens 算法)
│   │   └── energy.py       # EnergyEngine (EnergyLens 算法)
│   ├── ui/
│   │   ├── main_window.py  # 主視窗佈局
│   │   ├── control_panel.py# 參數控制面板 (繼承 ValueLens 審美)
│   │   └── viewport.py     # 影像顯示組件
│   ├── utils/
│   │   ├── store.py        # 狀態持久化 (從 ValueLens 移植)
│   │   ├── qt_image.py     # 影像格式轉換 (從 ValueLens 移植)
│   │   └── clipboard.py    # 處理貼上 (Ctrl+V) 的新邏輯
│   └── app.py              # 啟動器
├── main.py                 # 入口
└── requirements.txt        # 依賴清單
```

## 3. 推薦移植的「漂亮代碼」 (Reuse Components)

### A. 全域狀態管理 (utils/store.py)
這套 AppStore 邏輯在 ValueLens 中運作得非常穩定，建議直接沿用，它能完美處理 UI 與渲染之間的同步。

```python
# 從 ValueLens/core/store.py 移植並簡化
from PySide6.QtCore import QObject, Signal

class AppStore(QObject):
    state_changed = Signal(list)
    def __init__(self, manager):
        super().__init__()
        self._manager = manager
        self._settings = self._manager.load()
        
    def update(self, **kwargs):
        changed_keys = []
        for key, value in kwargs.items():
            if hasattr(self._settings, key):
                if getattr(self._settings, key) != value:
                    setattr(self._settings, key, value)
                    changed_keys.append(key)
        
        if changed_keys:
            self._manager.save(self._settings)
            self.state_changed.emit(changed_keys)
```

### B. 影像格式轉換 (utils/qt_image.py)
這套 NumPy 與 QImage 的轉換邏輯是高性能顯示的核心。

```python
import cv2
import numpy as np
from PySide6.QtGui import QImage

def bgr_to_qimage(image: np.ndarray) -> QImage:
    rgb = np.ascontiguousarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    h, w, _ = rgb.shape
    return QImage(rgb.data, w, h, rgb.strides[0], QImage.Format.Format_RGB888)
```

## 4. 核心引擎邏輯 (The New Logic)
由於改為「匯入模式」，我們可以使用更高品質的算法：

### ShapeEngine (大塊面模式)
邏輯：先進行雙邊濾波（Bilateral Filter）保留邊緣並抹除細節，再進行 K-Means 聚類或階調化。

```python
def process_shape(img, clusters=5, smoothing=10):
    # 1. 強力平滑化
    blurred = cv2.bilateralFilter(img, d=9, sigmaColor=smoothing*10, sigmaSpace=7)
    # 2. 減少顏色 (K-Means)
    data = blurred.reshape((-1, 3)).astype(np.float32)
    _, labels, centers = cv2.kmeans(data, clusters, None, 
        (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0), 10, cv2.KMEANS_RANDOM_CENTERS)
    centers = np.uint8(centers)
    res = centers[labels.flatten()]
    return res.reshape((img.shape))
```

### EnergyEngine (視覺重心模式)
邏輯：計算畫面的能量梯度，並用高斯模糊將壓力「視覺化」。

```python
def process_energy(img, sensitivity=1.0, blur_radius=25):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # 計算梯度 (能量)
    grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    mag = cv2.magnitude(grad_x, grad_y)
    # 正規化與靈敏度調整
    mag = np.uint8(np.clip(mag * sensitivity, 0, 255))
    # 讓能量「暈開」變成熱點圖
    heatmap = cv2.GaussianBlur(mag, (blur_radius*2+1, blur_radius*2+1), 0)
    return cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
```

## 5. 新增功能：剪貼簿支援 (utils/clipboard.py)
這將極大提升你的使用體驗，讓你隨時從瀏覽器或畫圖軟體複製圖片後，在 CompLens 直接 Ctrl+V。

```python
from PySide6.QtWidgets import QApplication

def get_image_from_clipboard():
    clipboard = QApplication.clipboard()
    mime_data = clipboard.mimeData()
    if mime_data.hasImage():
        qimage = clipboard.image()
        # 使用 qt_image 工具轉成 NumPy
        return qimage_to_numpy(qimage)
    return None
```

## 6. 第一步動作指南 (Action Plan)
- 環境初始化：建立 CompLens 資料夾，安裝 PySide6, opencv-python, numpy。
- 移植 UI 骨架：從 ValueLens 複製 control_panel.py，將標題改為 CompLens，移除所有關於擷取的按鈕，加入一個「Paste Image (Ctrl+V)」的說明標籤。
- 實作基礎顯示：確保匯入圖片後，能正確在 Viewport 中顯示。
- 注入靈魂：按照上面的公式實作 ShapeEngine，體驗大塊面帶來的構圖直觀感。

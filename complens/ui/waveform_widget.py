import cv2
import numpy as np
from PySide6.QtWidgets import QLabel
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtCore import Qt

class WaveformWidget(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(200, 150)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: black; border-radius: 6px;")

    def update_waveform(self, result_bgr: np.ndarray):
        """接收目前處理完的圖像，產生波形圖並顯示"""
        if result_bgr is None:
            self.clear()
            return
            
        h, w = self.height(), self.width()
        if h <= 0 or w <= 0: return

        # 將輸入圖像轉為灰階與彩色縮放版
        img_resized = cv2.resize(result_bgr, (w, h)).astype(np.float32)
        gray = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (w, h))
        
        # 建立黑底畫布
        wf_rgb = np.zeros((h, w, 3), dtype=np.float32)
        
        # 向量化計算：將每個像素的顏色，根據其明度(gray)打在波形圖對應的 Y 軸上
        mapped_y = h - 1 - (gray / 255.0 * (h - 1)).astype(int)
        x_indices = np.broadcast_to(np.arange(w), (h, w))
        
        # 核心：疊加色彩
        np.add.at(wf_rgb, (mapped_y, x_indices), img_resized)
                
        # 使用開根號提亮微弱訊號，並標準化
        wf_rgb = np.sqrt(wf_rgb)
        max_val = wf_rgb.max()
        if max_val > 0:
            wf_rgb = (wf_rgb / max_val * 255).astype(np.uint8)
        else:
            wf_rgb = wf_rgb.astype(np.uint8)
            
        # 加上專業的 IRE 亮度標尺 (0%, 25%, 50%, 75%, 100%)
        for ire in [0, 25, 50, 75, 100]:
            y_line = int(h - 1 - (ire / 100.0) * (h - 1))
            # 畫暗色格線
            cv2.line(wf_rgb, (0, y_line), (w, y_line), (60, 60, 60), 1)
            # 標上數值 (100 在最上面，0 在最下面)
            text_y = y_line - 4 if y_line > 15 else y_line + 12
            cv2.putText(wf_rgb, f"{ire}", (5, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (120, 120, 120), 1)
        
        # 為了配合 Qt，確保資料是 contiguous
        wf_rgb = np.ascontiguousarray(wf_rgb)
        
        h_wf, w_wf, ch = wf_rgb.shape
        bytes_per_line = ch * w_wf
        # OpenCV 是 BGR，轉成 RGB 給 Qt
        wf_rgb_qt = cv2.cvtColor(wf_rgb, cv2.COLOR_BGR2RGB)
        qimg = QImage(wf_rgb_qt.data, w_wf, h_wf, bytes_per_line, QImage.Format_RGB888)
        
        # 使用 setPixmap 確保執行緒安全並避免 QPainter 崩潰
        self.setPixmap(QPixmap.fromImage(qimg.copy()))

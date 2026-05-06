import math
import cv2
import numpy as np
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QColor, QConicalGradient, QPen, QBrush

class GamutWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(150, 150)
        self.colors = [] 
        self.proportions = []

    def update_colors(self, bgr_colors: np.ndarray, proportions: np.ndarray):
        """接收顏色與佔比"""
        self.colors = bgr_colors
        self.proportions = proportions
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        # 留邊給外環
        radius = min(w, h) / 2 - 20
        center = QPointF(w / 2, h / 2)

        # 1. 繪製背景色輪
        grad = QConicalGradient(center, 0)
        for i in range(361):
            grad.setColorAt(i / 360.0, QColor.fromHsv(i % 360, 150, 255))
        painter.setBrush(grad)
        painter.setPen(Qt.NoPen)
        painter.setOpacity(0.12)
        painter.drawEllipse(center, radius, radius)
        painter.setOpacity(1.0)

        # 2. 繪製極坐標參考線 (十字)
        painter.setPen(QPen(QColor(255, 255, 255, 25), 1))
        painter.drawLine(center.x() - radius, center.y(), center.x() + radius, center.y())
        painter.drawLine(center.x(), center.y() - radius, center.x(), center.y() + radius)

        # 3. 繪製顏色點與重心計算
        avg_x, avg_y = 0, 0
        
        if len(self.colors) > 0:
            # 依照比例排序，讓小的點畫在上面
            sorted_indices = np.argsort(self.proportions)[::-1]
            
            for idx in sorted_indices:
                bgr = self.colors[idx]
                prop = self.proportions[idx]
                
                # BGR -> HSV (取得 H, S, V)
                pixel = np.uint8([[bgr]])
                hsv = cv2.cvtColor(pixel, cv2.COLOR_BGR2HSV)[0][0]
                h_cv, s_cv, v_cv = hsv[0], hsv[1], hsv[2]

                angle_rad = math.radians(h_cv * 2)
                dist = (s_cv / 255.0) * radius
                
                px = center.x() + dist * math.cos(angle_rad)
                py = center.y() - dist * math.sin(angle_rad)

                # 累加重心
                avg_x += (px - center.x()) * prop
                avg_y += (py - center.y()) * prop

                # 圓圈大小 (佔比決定)
                dot_r = 4 + prop * 40 

                # ── 繪製邏輯 ──
                # A. 繪製明度外環 (Luminance Ring)
                # 使用灰階色代表明度 (V)，V 越高邊框越白，V 越低邊框越黑
                lum_color = QColor(v_cv, v_cv, v_cv)
                painter.setPen(QPen(lum_color, 2.5)) # 較粗的邊框
                
                # B. 繪製半透明主體色
                c = QColor(bgr[2], bgr[1], bgr[0], 180) # 180/255 約 70% 透明度
                painter.setBrush(QBrush(c))
                
                painter.drawEllipse(QPointF(px, py), dot_r, dot_r)
                
                # C. 中心加個小亮點
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(255, 255, 255, 100)))
                painter.drawEllipse(QPointF(px, py), 1.5, 1.5)

            # 4. 繪製色彩重心線
            if abs(avg_x) > 1 or abs(avg_y) > 1:
                painter.setPen(QPen(Qt.white, 2, Qt.DashLine))
                painter.setOpacity(0.4)
                painter.drawLine(center, QPointF(center.x() + avg_x * 2.5, center.y() + avg_y * 2.5))
                painter.setOpacity(1.0)

        # 5. 裝飾外圈
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 40), 1.5))
        painter.drawEllipse(center, radius, radius)
        
        # 必須確保釋放 painter 資源
        painter.end()

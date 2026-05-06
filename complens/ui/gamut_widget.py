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
        radius = min(w, h) / 2 - 15
        center = QPointF(w / 2, h / 2)

        # 1. 繪製背景色輪
        grad = QConicalGradient(center, 0)
        for i in range(361):
            grad.setColorAt(i / 360.0, QColor.fromHsv(i % 360, 150, 255))
        painter.setBrush(grad)
        painter.setPen(Qt.NoPen)
        painter.setOpacity(0.15)
        painter.drawEllipse(center, radius, radius)
        painter.setOpacity(1.0)

        # 2. 繪製極坐標參考線
        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
        painter.drawEllipse(center, radius * 0.5, radius * 0.5)
        painter.drawLine(center.x() - radius, center.y(), center.x() + radius, center.y())
        painter.drawLine(center.x(), center.y() - radius, center.x(), center.y() + radius)

        # 3. 繪製顏色點與重心計算
        avg_x, avg_y = 0, 0
        
        if len(self.colors) > 0:
            for i, bgr in enumerate(self.colors):
                prop = self.proportions[i] if i < len(self.proportions) else 0.1
                
                # BGR -> HSV
                pixel = np.uint8([[bgr]])
                hsv = cv2.cvtColor(pixel, cv2.COLOR_BGR2HSV)[0][0]
                h_cv, s_cv, _ = hsv[0], hsv[1], hsv[2]

                angle_rad = math.radians(h_cv * 2)
                dist = (s_cv / 255.0) * radius
                
                px = center.x() + dist * math.cos(angle_rad)
                py = center.y() - dist * math.sin(angle_rad)

                # 累加重心
                avg_x += (px - center.x()) * prop
                avg_y += (py - center.y()) * prop

                # 圓圈大小由佔比決定 (最小 4, 最大 15)
                dot_r = 4 + prop * 30 

                c = QColor(bgr[2], bgr[1], bgr[0])
                painter.setPen(QPen(Qt.white, 1))
                painter.setBrush(QBrush(c))
                painter.drawEllipse(QPointF(px, py), dot_r, dot_r)

            # 繪製色彩重心線 (Balance Line)
            if abs(avg_x) > 1 or abs(avg_y) > 1:
                painter.setPen(QPen(Qt.white, 2, Qt.DashLine))
                painter.setOpacity(0.6)
                painter.drawLine(center, QPointF(center.x() + avg_x * 2, center.y() + avg_y * 2))
                painter.setOpacity(1.0)

        # 4. 裝飾外圈
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 50), 2))
        painter.drawEllipse(center, radius, radius)

from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QWidget
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QImage, QClipboard, QGuiApplication

class Viewport(QFrame):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setObjectName("viewport")
        self.setStyleSheet("QFrame#viewport { background: #111; border: 1px solid #333; }")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header: 標題 + 截圖按鈕
        header = QWidget()
        header.setFixedHeight(30)
        header.setStyleSheet("background: #222; border-bottom: 1px solid #333;")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 0, 5, 0)
        
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("color: #888; font-size: 11px; font-weight: bold;")
        
        self.btn_copy = QPushButton("📸 Copy")
        self.btn_copy.setFixedSize(60, 20)
        self.btn_copy.setStyleSheet("""
            QPushButton { 
                background: #444; border: none; border-radius: 3px; 
                color: #ccc; font-size: 10px; font-weight: bold;
            }
            QPushButton:hover { background: #5c9; color: #fff; }
            QPushButton:pressed { background: #4a8; }
        """)
        self.btn_copy.clicked.connect(self._copy_to_clipboard)
        self.btn_copy.hide() # 沒圖片時隱藏
        
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_copy)
        layout.addWidget(header)
        
        # 圖片顯示區
        self.display = QLabel()
        self.display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.display)

    def set_pixmap(self, pixmap: QPixmap):
        if pixmap:
            # 根據視窗大小縮放圖片
            scaled = pixmap.scaled(
                self.display.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.display.setPixmap(scaled)
            self.btn_copy.show()
        else:
            self.display.clear()
            self.btn_copy.hide()

    def clear(self):
        self.display.clear()
        self.btn_copy.hide()

    def resizeEvent(self, event):
        # 視窗縮放時重新調整圖片（如果有的話）
        if self.display.pixmap():
            self.set_pixmap(self.display.pixmap())
        super().resizeEvent(event)

    def _copy_to_clipboard(self):
        pixmap = self.display.pixmap()
        if pixmap:
            QGuiApplication.clipboard().setPixmap(pixmap)
            # 簡單的視覺回饋
            self.btn_copy.setText("✅ Copied!")
            from PySide6.QtCore import QTimer
            QTimer.singleShot(1000, lambda: self.btn_copy.setText("📸 Copy"))

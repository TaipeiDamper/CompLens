import sys
import cv2
import numpy as np
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame, QLabel
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShortcut, QKeySequence

from .viewport import Viewport
from .control_panel import ControlPanel
from ..core.engine import ProcessingEngine
from ..utils.qt_image import numpy_to_pixmap
from ..utils.store import AppStore
from ..utils.clipboard import get_clipboard_image
from .gamut_widget import GamutWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CompLens - 構圖透鏡")
        self.resize(1400, 900)
        self.setStyleSheet("background-color: #1e1e1e; color: #eee;")

        self.store = AppStore()
        self.engine = ProcessingEngine(self.store)

        self._setup_ui()
        self._setup_connections()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)

        # 1. Ref View (左)
        self.viewport_ref = Viewport("Reference (原始圖)")
        main_layout.addWidget(self.viewport_ref, 1)

        # 2. Result View (中)
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(0, 0, 0, 0)
        
        self.viewport_res = Viewport("Analysis Result (分析結果)")
        center_layout.addWidget(self.viewport_res, 3)
        
        # ── 色域分析儀 (移到中間下方) ──
        analysis_box = QFrame()
        analysis_box.setStyleSheet("background: #252525; border-radius: 10px; border: 1px solid #333;")
        analysis_box.setFixedHeight(220)
        ab_layout = QHBoxLayout(analysis_box)
        
        info_layout = QVBoxLayout()
        info_title = QLabel("🎨 色彩分佈與重心")
        info_title.setStyleSheet("font-weight: bold; color: #aaa; border: none;")
        info_desc = QLabel("圓圈大小：色彩面積\n距離中心：飽和度\n虛線方向：整體色彩重心")
        info_desc.setStyleSheet("color: #666; font-size: 11px; border: none;")
        info_layout.addWidget(info_title)
        info_layout.addWidget(info_desc)
        info_layout.addStretch()
        
        self.gamut = GamutWidget()
        self.gamut.setFixedSize(180, 180)
        
        ab_layout.addLayout(info_layout, 1)
        ab_layout.addWidget(self.gamut)
        ab_layout.addStretch(1)
        
        center_layout.addWidget(analysis_box)
        main_layout.addWidget(center_widget, 2)

        # 3. Control Panel (右)
        self.control_panel = ControlPanel(self.store)
        main_layout.addWidget(self.control_panel)

    def _setup_connections(self):
        self.engine.result_ready.connect(self._on_result_ready)
        self.engine.image_cleared.connect(self._on_image_cleared)
        self.engine.colors_updated.connect(self.gamut.update_colors) # 串連到新的 gamut 位置
        self.control_panel.clear_requested.connect(self.engine.clear_image)

        # 快捷鍵 Ctrl+V
        self.shortcut_paste = QShortcut(QKeySequence("Ctrl+V"), self)
        self.shortcut_paste.activated.connect(self._on_paste)

    def _on_result_ready(self, img):
        pixmap = numpy_to_pixmap(img)
        self.viewport_res.set_pixmap(pixmap)

    def _on_image_cleared(self):
        self.viewport_ref.clear()
        self.viewport_res.clear()

    def _on_paste(self):
        img = get_clipboard_image()
        if img is not None:
            self.viewport_ref.set_pixmap(numpy_to_pixmap(img))
            self.engine.set_image(img)

    # 拖曳導入支援
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        for f in files:
            img = cv2.imdecode(np.fromfile(f, dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is not None:
                self.viewport_ref.set_pixmap(numpy_to_pixmap(img))
                self.engine.set_image(img)
                break

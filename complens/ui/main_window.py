from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QSplitter
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QKeySequence, QShortcut
from .viewport import Viewport
from .control_panel import ControlPanel
from ..core.engine import ProcessingEngine
from ..utils.store import AppStore
from ..utils.clipboard import get_image_from_clipboard
from ..utils.qt_image import numpy_to_pixmap
import cv2


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CompLens - Composition Analyzer")
        self.resize(1400, 800)
        self.setAcceptDrops(True)

        # 深色主題樣式
        self.setStyleSheet("""
            QMainWindow, QWidget { background-color: #1e1e1e; color: #eee; }
            QSplitter::handle { background: #333; }
            /* 強化勾選框樣式 */
            QCheckBox { spacing: 8px; font-size: 14px; color: #eee; }
            QCheckBox::indicator { width: 18px; height: 18px; border: 2px solid #555; border-radius: 4px; background: #2a2a2a; }
            QCheckBox::indicator:checked { background-color: #5c9; border-color: #5c9; }
        """)

        self.store = AppStore()
        self.engine = ProcessingEngine(self.store)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)

        # 1. 原圖視窗 (Ref)
        self.view_ref = Viewport("REFERENCE (ORIGINAL)")
        self.splitter.addWidget(self.view_ref)

        # 2. 結果視窗 (Result)
        self.view_result = Viewport("COMPOSITION RESULT")
        self.splitter.addWidget(self.view_result)

        # 3. 控制面板
        self.control_panel = ControlPanel(self.store)
        self.control_panel.clear_requested.connect(self._on_clear_requested)
        self.splitter.addWidget(self.control_panel)

        # 設定初始比例 [左:中:右]
        self.splitter.setSizes([500, 500, 320])

        main_layout.addWidget(self.splitter)

        # 信號連接
        self.engine.result_ready.connect(self._on_result_ready)
        self.engine.image_cleared.connect(self._on_image_cleared)

        # 快捷鍵 Ctrl+V
        self.shortcut_paste = QShortcut(QKeySequence("Ctrl+V"), self)
        self.shortcut_paste.activated.connect(self.handle_paste)

    # ── 圖片輸入 ──

    def _load_image(self, img):
        """統一的圖片載入入口。"""
        if img is not None:
            self.view_ref.set_pixmap(numpy_to_pixmap(img))
            self.engine.set_image(img)

    def handle_paste(self):
        img = get_image_from_clipboard()
        self._load_image(img)

    # ── 拖曳導入 ──

    def dragEnterEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls():
            # 檢查是否包含圖片檔案
            for url in mime.urls():
                path = url.toLocalFile().lower()
                if path.endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp', '.tiff')):
                    event.acceptProposedAction()
                    return
        if mime.hasImage():
            event.acceptProposedAction()

    def dropEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                path = url.toLocalFile()
                if path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp', '.tiff')):
                    img = cv2.imread(path)
                    if img is not None:
                        self._load_image(img)
                    return

    # ── 清除 ──

    def _on_clear_requested(self):
        self.engine.clear_image()

    def _on_image_cleared(self):
        self.view_ref.clear()
        self.view_result.clear()

    # ── 結果顯示 ──

    def _on_result_ready(self, result):
        if result is not None:
            self.view_result.set_pixmap(numpy_to_pixmap(result))

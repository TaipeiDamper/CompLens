from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider,
    QCheckBox, QFrame, QPushButton
)
from PySide6.QtCore import Qt, Signal, QMimeData
from PySide6.QtGui import QDrag, QCursor


class ProcessingBlock(QFrame):
    """可拖曳、可 bypass 的處理區塊。"""
    bypass_changed = Signal(str, bool)
    swap_requested = Signal(str, str)

    def __init__(self, block_id, title, description, store, parent=None):
        super().__init__(parent)
        self.block_id = block_id
        self.store = store
        self.setObjectName("processingBlock")
        self.setAcceptDrops(True)
        self._drag_start = None
        self._update_border(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(6)

        # 頂部：拖曳把手 + 啟用勾選
        header = QHBoxLayout()
        header.setSpacing(8)

        self.drag_handle = QLabel("⠿")
        self.drag_handle.setStyleSheet("font-size: 20px; color: #666; padding: 0 2px;")
        self.drag_handle.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))

        self.enable_check = QCheckBox(title)
        self.enable_check.setChecked(self.store.get(f"{block_id}_enabled", True))
        self.enable_check.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.enable_check.toggled.connect(self._on_toggle)

        header.addWidget(self.drag_handle)
        header.addWidget(self.enable_check, 1)
        layout.addLayout(header)

        # 說明文字
        self.desc_label = QLabel(description)
        self.desc_label.setWordWrap(True)
        self.desc_label.setStyleSheet("color: #999; font-size: 11px; margin-left: 28px;")
        layout.addWidget(self.desc_label)

        # 參數容器
        self.params_widget = QWidget()
        self.params_layout = QVBoxLayout(self.params_widget)
        self.params_layout.setContentsMargins(28, 4, 0, 0)
        self.params_layout.setSpacing(2)
        layout.addWidget(self.params_widget)

    def add_slider(self, label_text, tip_text, min_v, max_v, default_v, callback):
        row = QHBoxLayout()
        row.setSpacing(6)
        name = QLabel(label_text)
        name.setStyleSheet("color: #bbb; font-size: 12px; min-width: 70px;")
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setMinimum(min_v)
        slider.setMaximum(max_v)
        slider.setValue(default_v)
        val = QLabel(str(default_v))
        val.setStyleSheet("color: #aaa; font-size: 11px; min-width: 24px;")
        val.setAlignment(Qt.AlignmentFlag.AlignRight)
        slider.valueChanged.connect(lambda v: (val.setText(str(v)), callback(v)))
        row.addWidget(name)
        row.addWidget(slider, 1)
        row.addWidget(val)
        self.params_layout.addLayout(row)

        tip = QLabel(tip_text)
        tip.setStyleSheet("color: #666; font-size: 10px; margin-left: 70px;")
        self.params_layout.addWidget(tip)

    def _on_toggle(self, checked):
        self.store.update(**{f"{self.block_id}_enabled": checked})
        # 不 disable 滑桿，僅透過文字顏色提示狀態
        title_color = "#eee" if checked else "#666"
        desc_color = "#999" if checked else "#444"
        param_color = "#bbb" if checked else "#555"
        self.enable_check.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {title_color};")
        self.desc_label.setStyleSheet(f"color: {desc_color}; font-size: 11px; margin-left: 28px;")

    def _update_border(self, highlight):
        color = "#5c9" if highlight else "#444"
        self.setStyleSheet(
            f"QFrame#processingBlock {{ border: 1px solid {color}; "
            f"border-radius: 6px; background: #2a2a2a; }}"
        )

    # ── 拖曳邏輯 ──
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle_rect = self.drag_handle.geometry()
            if handle_rect.adjusted(-5, -5, 20, 5).contains(event.pos()):
                self._drag_start = event.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_start is not None:
            if (event.pos() - self._drag_start).manhattanLength() > 10:
                drag = QDrag(self)
                mime = QMimeData()
                mime.setText(self.block_id)
                drag.setMimeData(mime)
                drag.setPixmap(self.grab().scaled(
                    self.width() // 2, self.height() // 2,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                ))
                drag.exec(Qt.DropAction.MoveAction)
                self._drag_start = None
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_start = None
        super().mouseReleaseEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText() and event.mimeData().text() != self.block_id:
            event.acceptProposedAction()
            self._update_border(True)

    def dragLeaveEvent(self, event):
        self._update_border(False)

    def dropEvent(self, event):
        source_id = event.mimeData().text()
        if source_id != self.block_id:
            self.swap_requested.emit(source_id, self.block_id)
        self._update_border(False)
        event.acceptProposedAction()


class ControlPanel(QWidget):
    clear_requested = Signal()

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.setFixedWidth(320)
        self._blocks = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        # 標題區
        header_row = QHBoxLayout()
        title = QLabel("CompLens")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        
        self.btn_clear = QPushButton("🗑️ Clear")
        self.btn_clear.setFixedSize(70, 26)
        self.btn_clear.setStyleSheet("""
            QPushButton { 
                background: #444; border: 1px solid #555; border-radius: 4px; 
                color: #ccc; font-size: 11px;
            }
            QPushButton:hover { background: #c55; color: #fff; border-color: #c55; }
        """)
        self.btn_clear.clicked.connect(self.clear_requested.emit)
        
        header_row.addWidget(title)
        header_row.addStretch()
        header_row.addWidget(self.btn_clear)
        root.addLayout(header_row)

        sub = QLabel("構圖透鏡 — 拖曳區塊調整順序，勾選開關步驟")
        sub.setStyleSheet("color: #777; font-size: 11px; margin-bottom: 4px;")
        sub.setWordWrap(True)
        root.addWidget(sub)

        # 區塊容器
        self._block_layout = QVBoxLayout()
        self._block_layout.setSpacing(6)
        root.addLayout(self._block_layout)

        # 建立區塊
        self._create_blocks()

        # 依照儲存的順序排列
        order = self.store.get("block_order", ["shape", "energy"])
        for bid in order:
            if bid in self._blocks:
                self._block_layout.addWidget(self._blocks[bid])

        root.addStretch()

        info = QLabel("Ctrl+V 貼上圖片開始分析\n拖 ⠿ 可調整處理順序")
        info.setStyleSheet("color: #555; font-size: 11px;")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(info)

    def _create_blocks(self):
        # ── Shape ──
        shape = ProcessingBlock(
            "shape",
            "🎨 色塊化 (Shape)",
            "將照片壓成少量顏色，建立大塊面結構。",
            self.store,
        )
        shape.add_slider(
            "色塊數", "Clusters: 越多細節越豐富",
            2, 20, self.store.get("shape_clusters", 5),
            lambda v: self.store.update(shape_clusters=v),
        )
        shape.add_slider(
            "抹除強度", "Smoothing: 越高形狀越簡化",
            1, 30, self.store.get("shape_smoothing", 10),
            lambda v: self.store.update(shape_smoothing=v),
        )
        shape.add_slider(
            "相反色強度", "Complementary: 融入互補色增加變化",
            0, 100, int(self.store.get("shape_complementary", 0.0) * 100),
            lambda v: self.store.update(shape_complementary=v / 100.0),
        )
        shape.swap_requested.connect(self._swap_blocks)
        self._blocks["shape"] = shape

        # ── Notan ──
        notan = ProcessingBlock(
            "notan",
            "☯️ 二值化 (Notan)",
            "建立純黑與純白的極簡明暗研究。",
            self.store,
        )
        notan.add_slider(
            "黑白閥值", "Threshold: 控制明暗分界點",
            1, 254, self.store.get("notan_threshold", 127),
            lambda v: self.store.update(notan_threshold=v),
        )
        notan.add_slider(
            "套用比例", "Ratio: 0=原圖 ↔ 100=純黑白",
            0, 100, int(self.store.get("notan_ratio", 1.0) * 100),
            lambda v: self.store.update(notan_ratio=v / 100.0),
        )
        notan.swap_requested.connect(self._swap_blocks)
        self._blocks["notan"] = notan

        # ── Edges ──
        edges = ProcessingBlock(
            "edges",
            "✒️ 邊緣線 (Edges)",
            "提取輪廓線。建議放在色塊化之後使用。",
            self.store,
        )
        edges.add_slider(
            "靈敏度", "Sensitivity: 越高線條越多",
            1, 254, self.store.get("edges_sensitivity", 150),
            lambda v: self.store.update(edges_sensitivity=v),
        )
        # 線條粗細改為 0~300 代表 0.0~3.0
        edges.add_slider(
            "線條粗細", "Thickness: 支援平滑過度 (0.0~3.0)",
            0, 300, int(self.store.get("edges_thickness", 1.0) * 100),
            lambda v: self.store.update(edges_thickness=v / 100.0),
        )
        edges.swap_requested.connect(self._swap_blocks)
        self._blocks["edges"] = edges

        # ── Energy (已封存) ──
        # energy = ProcessingBlock(
        #     "energy",
        #     "🔥 能量圖 (Energy)",
        #     "偵測畫面焦點。紅=高能量，藍=安靜區域。",
        #     self.store,
        # )
        # energy.add_slider(
        #     "靈敏度", "Sensitivity: 影響偵測強度",
        #     1, 50, int(self.store.get("energy_sensitivity", 1.0) * 10),
        #     lambda v: self.store.update(energy_sensitivity=v / 10.0),
        # )
        # energy.add_slider(
        #     "暈染範圍", "Blur: 能量發散程度",
        #     1, 50, self.store.get("energy_blur", 25),
        #     lambda v: self.store.update(energy_blur=v),
        # )
        # energy.swap_requested.connect(self._swap_blocks)
        # self._blocks["energy"] = energy

    def _swap_blocks(self, source_id, target_id):
        """交換兩個區塊的位置並更新 store。"""
        src = self._blocks.get(source_id)
        tgt = self._blocks.get(target_id)
        if not src or not tgt:
            return

        src_idx = self._block_layout.indexOf(src)
        tgt_idx = self._block_layout.indexOf(tgt)

        # 從 layout 中移除再按新順序插入
        self._block_layout.removeWidget(src)
        self._block_layout.removeWidget(tgt)

        if src_idx < tgt_idx:
            self._block_layout.insertWidget(src_idx, tgt)
            self._block_layout.insertWidget(tgt_idx, src)
        else:
            self._block_layout.insertWidget(tgt_idx, src)
            self._block_layout.insertWidget(src_idx, tgt)

        # 更新 store 中的順序
        new_order = []
        for i in range(self._block_layout.count()):
            w = self._block_layout.itemAt(i).widget()
            if w and hasattr(w, "block_id"):
                new_order.append(w.block_id)
        self.store.update(block_order=new_order)

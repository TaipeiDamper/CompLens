from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider,
    QCheckBox, QFrame, QPushButton, QScrollArea
)
from PySide6.QtCore import Qt, Signal, QMimeData
from PySide6.QtGui import QDrag, QCursor
from .gamut_widget import GamutWidget


class ProcessingBlock(QFrame):
    """可拖曳、可 bypass 的處理區塊。"""
    swap_requested = Signal(str, str)

    def __init__(self, block_id, title, description, store, parent=None):
        super().__init__(parent)
        self.block_id = block_id
        self.store = store
        self.setAcceptDrops(True)
        self.setObjectName("processingBlock")
        
        self._update_border(False)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Header
        header = QHBoxLayout()
        header.setSpacing(8)
        self.drag_handle = QLabel("⠿")
        self.drag_handle.setStyleSheet("color: #555; font-size: 18px;")
        self.drag_handle.setCursor(Qt.CursorShape.OpenHandCursor)
        
        is_enabled = self.store.get(f"{block_id}_enabled", True)
        self.enable_check = QCheckBox(title)
        self.enable_check.setChecked(is_enabled)
        self.enable_check.toggled.connect(self._on_toggle)
        self._update_checkbox_style(is_enabled)
        
        header.addWidget(self.drag_handle)
        header.addWidget(self.enable_check)
        header.addStretch()
        layout.addLayout(header)

        # 描述
        self.desc_label = QLabel(description)
        self.desc_label.setStyleSheet(f"color: {'#999' if is_enabled else '#444'}; font-size: 11px; margin-left: 28px;")
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        # 參數區
        self.params_widget = QWidget()
        self.params_layout = QVBoxLayout(self.params_widget)
        self.params_layout.setContentsMargins(28, 0, 0, 0)
        self.params_layout.setSpacing(10)
        self.params_widget.setVisible(is_enabled) # 預設依據開關決定是否顯示
        layout.addWidget(self.params_widget)

    def _update_checkbox_style(self, checked):
        # 明顯的巨大打勾框與顏色
        text_color = "#fff" if checked else "#666"
        check_style = f"""
            QCheckBox {{ font-size: 15px; font-weight: bold; color: {text_color}; }}
            QCheckBox::indicator {{ width: 22px; height: 22px; border-radius: 4px; border: 2px solid #555; background: #222; }}
            QCheckBox::indicator:checked {{ background: #5c9; border: 2px solid #5c9; }}
        """
        self.enable_check.setStyleSheet(check_style)

    def add_slider(self, label_text, tip_text, min_v, max_v, default_v, callback):
        row = QHBoxLayout()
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

    def add_custom_widget(self, widget):
        self.params_layout.addWidget(widget)

    def _on_toggle(self, checked):
        self.store.update(**{f"{self.block_id}_enabled": checked})
        self._update_checkbox_style(checked)
        self.params_widget.setVisible(checked) # 動態折疊/展開參數區
        
        desc_color = "#999" if checked else "#444"
        self.desc_label.setStyleSheet(f"color: {desc_color}; font-size: 11px; margin-left: 28px;")

    def _update_border(self, highlight):
        color = "#5c9" if highlight else "#444"
        self.setStyleSheet(
            f"QFrame#processingBlock {{ border: 1px solid {color}; "
            f"border-radius: 6px; background: #2a2a2a; }}"
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle_rect = self.drag_handle.geometry()
            if handle_rect.adjusted(-5, -5, 20, 5).contains(event.pos()):
                drag = QDrag(self)
                mime = QMimeData()
                mime.setText(self.block_id)
                drag.setMimeData(mime)
                # 修正：QDrag 不支援 setCursor
                drag.exec_(Qt.DropAction.MoveAction)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText() and event.mimeData().text() != self.block_id:
            self._update_border(True)
            event.accept()

    def dragLeaveEvent(self, event):
        self._update_border(False)

    def dropEvent(self, event):
        self._update_border(False)
        source_id = event.mimeData().text()
        self.swap_requested.emit(source_id, self.block_id)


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

        header_row = QHBoxLayout()
        title = QLabel("CompLens")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        self.btn_clear = QPushButton("🗑️ Clear")
        self.btn_clear.setFixedSize(70, 26)
        self.btn_clear.setStyleSheet("QPushButton { background: #444; border: 1px solid #555; border-radius: 4px; color: #ccc; font-size: 11px; } QPushButton:hover { background: #c55; color: #fff; }")
        self.btn_clear.clicked.connect(self.clear_requested.emit)
        header_row.addWidget(title)
        header_row.addStretch()
        header_row.addWidget(self.btn_clear)
        root.addLayout(header_row)

        sub = QLabel("構圖透鏡 — 拖曳區塊調整順序")
        sub.setStyleSheet("color: #777; font-size: 11px; margin-bottom: 4px;")
        root.addWidget(sub)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        content = QWidget()
        self.scroll_layout = QVBoxLayout(content)
        self.scroll_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll_layout.setSpacing(12)
        
        self._setup_blocks()
        self.scroll_layout.addStretch()
        
        scroll.setWidget(content)
        root.addWidget(scroll)

    def _setup_blocks(self):
        block_order = self.store.get("block_order", ["shape", "notan", "edges", "blur"])
        
        # 1. Shape
        shape = ProcessingBlock("shape", "🟢 色塊化 (Shape)", "將照片縮減為少量顏色，建立大塊面結構。", self.store)
        shape.add_slider("色塊數", "Clusters", 2, 20, self.store.get("shape_clusters", 5), lambda v: self.store.update(shape_clusters=v))
        shape.add_slider("抹除強度", "Smoothing", 1, 20, self.store.get("shape_smoothing", 10), lambda v: self.store.update(shape_smoothing=v))
        shape.add_slider("相反色強度", "Complementary", 0, 100, int(self.store.get("shape_complementary", 0.0) * 100), lambda v: self.store.update(shape_complementary=v / 100.0))
        shape.add_slider("套用比例", "Ratio", 0, 100, int(self.store.get("shape_ratio", 1.0) * 100), lambda v: self.store.update(shape_ratio=v / 100.0))
        shape.swap_requested.connect(self._swap_blocks)
        self._blocks["shape"] = shape

        # 2. Notan
        notan = ProcessingBlock("notan", "☯️ 明度研究 (Value)", "建立多階層明度結構。", self.store)
        notan.add_slider("明度階層", "Levels", 2, 10, self.store.get("notan_levels", 3), lambda v: self.store.update(notan_levels=v))
        notan.add_slider("黑白閥值", "Threshold", 1, 254, self.store.get("notan_threshold", 127), lambda v: self.store.update(notan_threshold=v))
        notan.add_slider("套用比例", "Ratio", 0, 100, int(self.store.get("notan_ratio", 0.5) * 100), lambda v: self.store.update(notan_ratio=v / 100.0))
        notan.swap_requested.connect(self._swap_blocks)
        self._blocks["notan"] = notan

        # 3. Edges
        edges = ProcessingBlock("edges", "🪄 邊緣線 (Edges)", "提取輪廓線。", self.store)
        edges.add_slider("靈敏度", "Sensitivity", 1, 254, self.store.get("edges_sensitivity", 150), lambda v: self.store.update(edges_sensitivity=v))
        edges.add_slider("線條粗細", "Thickness", 1, 30, int(self.store.get("edges_thickness", 1.0) * 10), lambda v: self.store.update(edges_thickness=v / 10.0))
        edges.swap_requested.connect(self._swap_blocks)
        self._blocks["edges"] = edges

        # 4. Blur
        blur = ProcessingBlock("blur", "🌫️ 大模糊 (Blur)", "檢查大塊面氣氛。", self.store)
        blur.add_slider("模糊強度", "Intensity", 1, 100, self.store.get("blur_intensity", 20), lambda v: self.store.update(blur_intensity=v))
        blur.swap_requested.connect(self._swap_blocks)
        self._blocks["blur"] = blur

        # 5. False Color
        fc = ProcessingBlock("false_color", "🌈 偽色彩 (False Color)", "快速檢視明度區間與曝光分佈。", self.store)
        fc.swap_requested.connect(self._swap_blocks)
        self._blocks["false_color"] = fc

        # 6. Zebra -> Bloom (內部 key 仍用 zebra 保持相容性)
        zb = ProcessingBlock("zebra", "✨ 高光柔焦 (Bloom)", "提取超過閥值的高光區域並加上柔和發光效果。", self.store)
        
        # 將原本的閥值 (255~100) 轉換為 0~100% 的「發光範圍」
        current_range = int((255 - self.store.get("zebra_threshold", 235)) / 155.0 * 100)
        zb.add_slider(
            "發光範圍", "Range (數值越大，發光區域越多)", 
            0, 100, current_range, 
            lambda v: self.store.update(zebra_threshold=255 - int((v / 100.0) * 155))
        )
        
        zb.swap_requested.connect(self._swap_blocks)
        self._blocks["zebra"] = zb

        # 7. Overlay
        ov = ProcessingBlock("overlay", "📐 構圖輔助線", "套用經典攝影/繪畫構圖網格。", self.store)
        ov.add_slider("網格類型", "0=三分法, 1=黃金比例, 2=十字置中", 0, 2, self.store.get("overlay_type", 0), lambda v: self.store.update(overlay_type=v))
        ov.swap_requested.connect(self._swap_blocks)
        self._blocks["overlay"] = ov

        for bid in block_order:
            if bid in self._blocks:
                self.scroll_layout.addWidget(self._blocks[bid])

    def _swap_blocks(self, source_id, target_id):
        order = self.store.get("block_order", ["shape", "notan", "false_color", "edges", "blur", "zebra", "overlay"])
        try:
            idx1 = order.index(source_id)
            idx2 = order.index(target_id)
            order[idx1], order[idx2] = order[idx2], order[idx1]
            self.store.update(block_order=order)
            for bid in ["shape", "notan", "false_color", "edges", "blur", "zebra", "overlay"]:
                if bid in self._blocks:
                    self.scroll_layout.removeWidget(self._blocks[bid])
            self.scroll_layout.takeAt(self.scroll_layout.count() - 1)
            for bid in order:
                if bid in self._blocks:
                    self.scroll_layout.addWidget(self._blocks[bid])
            self.scroll_layout.addStretch()
        except Exception as e:
            print(f"[UI] Swap error: {e}")

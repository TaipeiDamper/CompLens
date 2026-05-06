from PySide6.QtCore import QObject, Signal


class DummySettings:
    """臨時存儲類，用於開發階段。"""
    def __init__(self):
        # 管線順序
        self.block_order = ["shape", "notan", "false_color", "edges", "blur", "zebra", "overlay"]
        
        # 啟用狀態
        self.shape_enabled = True
        self.notan_enabled = False
        self.false_color_enabled = False
        self.edges_enabled = False
        self.blur_enabled = False
        self.zebra_enabled = False
        self.overlay_enabled = False
        
        # Shape 參數
        self.shape_clusters = 5
        self.shape_smoothing = 10
        self.shape_complementary = 0.0
        self.shape_ratio = 1.0     
        
        # Notan / Value 研究參數
        self.notan_threshold = 127
        self.notan_levels = 3      
        self.notan_ratio = 0.5     
        
        # Edges 參數
        self.edges_sensitivity = 150
        self.edges_thickness = 1.0
        
        # Blur 參數
        self.blur_intensity = 20   
        
        # Zebra 參數
        self.zebra_threshold = 235
        
        # Overlay 參數
        self.overlay_type = 0


class DummyManager:
    def load(self):
        return DummySettings()

    def save(self, settings):
        pass


class AppStore(QObject):
    state_changed = Signal(list)

    def __init__(self, manager=None):
        super().__init__()
        self._manager = manager or DummyManager()
        self._settings = self._manager.load()

    def get(self, key, default=None):
        return getattr(self._settings, key, default)

    def update(self, **kwargs):
        changed_keys = []
        for key, value in kwargs.items():
            if hasattr(self._settings, key):
                if getattr(self._settings, key) != value:
                    setattr(self._settings, key, value)
                    changed_keys.append(key)
            else:
                setattr(self._settings, key, value)
                changed_keys.append(key)

        if changed_keys:
            self._manager.save(self._settings)
            self.state_changed.emit(changed_keys)

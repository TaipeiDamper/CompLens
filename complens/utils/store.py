from PySide6.QtCore import QObject, Signal


class DummySettings:
    def __init__(self):
        # 管線順序
        self.block_order = ["shape", "notan", "edges", "energy"]
        
        # 啟用狀態
        self.shape_enabled = True
        self.notan_enabled = False
        self.edges_enabled = False
        self.energy_enabled = False
        
        # Shape 參數
        self.shape_clusters = 5
        self.shape_smoothing = 10
        self.shape_complementary = 0.0 # 0.0 ~ 1.0
        
        # Notan 參數
        self.notan_threshold = 127
        self.notan_ratio = 1.0 # 0.0 ~ 1.0
        
        # Edges 參數
        self.edges_sensitivity = 150
        self.edges_thickness = 1.0 # 0.0 ~ 3.0
        
        # Energy 參數
        self.energy_sensitivity = 1.0
        self.energy_blur = 25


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

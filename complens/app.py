import sys
import os

# 隱藏 Windows 特有的 DPI 警告
os.environ["QT_LOGGING_RULES"] = "qt.qpa.window=false"

from PySide6.QtWidgets import QApplication
from complens.ui.main_window import MainWindow

def run():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

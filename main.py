import sys
import multiprocessing
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont
from ui.main_window import MainWindow

_STYLE = """
QWidget {
    font-family: "Microsoft YaHei";
    font-size: 10pt;
    color: #2c2c2c;
}
QMainWindow, QDialog { background: #f0f2f5; }
QMenuBar { background: #e4e8ef; }
QMenuBar::item:selected { background: #c2d4ee; }
QMenu { background: #ffffff; border: 1px solid #c0cad8; }
QMenu::item { padding: 4px 24px 4px 12px; }
QMenu::item:selected { background: #c2d4ee; }
QPushButton {
    background: #dce8f8;
    border: 1px solid #a8bcd8;
    border-radius: 4px;
    padding: 3px 12px;
    min-height: 26px;
}
QPushButton:hover   { background: #c4d8f4; }
QPushButton:pressed { background: #9ab8e8; }
QPushButton:disabled { background: #d8d8d8; color: #909090; border-color: #c8c8c8; }
QTableWidget {
    background: #ffffff;
    alternate-background-color: #f0f4fa;
    gridline-color: #d0dae8;
    selection-background-color: #b8ccf0;
    selection-color: #1c1c1c;
    border: 1px solid #c8d4e4;
}
QHeaderView::section {
    background: #dae4f2;
    border: none;
    border-right: 1px solid #c0ccd8;
    border-bottom: 1px solid #c0ccd8;
    padding: 3px 6px;
    font-weight: bold;
}
QGroupBox {
    border: 1px solid #c0cad8;
    border-radius: 4px;
    margin-top: 8px;
    padding-top: 4px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 4px;
    color: #2858a0;
    font-weight: bold;
}
QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {
    background: #ffffff;
    border: 1px solid #c0cad8;
    border-radius: 3px;
    padding: 2px 5px;
    min-height: 22px;
}
QComboBox::drop-down { border: none; }
QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #6090d0;
}
QProgressBar {
    border: 1px solid #b0c0d8;
    border-radius: 4px;
    background: #e8eef8;
    text-align: center;
    min-height: 18px;
}
QProgressBar::chunk { background: #4880d8; border-radius: 3px; }
QTabWidget::pane { border: 1px solid #c0cad8; background: #f8fafc; }
QTabBar::tab {
    background: #dae4f2;
    border: 1px solid #c0cad8;
    border-bottom: none;
    padding: 5px 16px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected { background: #f8fafc; font-weight: bold; }
QTabBar::tab:hover    { background: #c8d8f2; }
QSplitter::handle     { background: #ccd4e0; }
QStatusBar            { background: #e4e8ef; }
QTextEdit             { background: #ffffff; border: 1px solid #c0cad8; border-radius: 3px; }
QScrollBar:vertical   { width: 10px; background: #eef0f4; }
QScrollBar::handle:vertical { background: #b8c8dc; border-radius: 4px; min-height: 20px; }
"""

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("耐久测试上位机")
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei", 10))
    app.setStyleSheet(_STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    multiprocessing.freeze_support()   # PyInstaller 打包必须
    main()

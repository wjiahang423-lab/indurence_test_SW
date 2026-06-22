from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                              QFormLayout, QSpinBox, QDoubleSpinBox,
                              QPushButton, QProgressBar, QLabel)
from PyQt5.QtCore import pyqtSignal, pyqtSlot

class ControlPage(QWidget):
    start_requested = pyqtSignal(float, int)
    pause_requested = pyqtSignal(bool)
    stop_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._paused = False
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        cfg_group = QGroupBox("测试参数")
        cfg_form = QFormLayout(cfg_group)

        self.hour_spin = QSpinBox()
        self.hour_spin.setRange(0, 9999)
        self.hour_spin.setSuffix(" 小时")
        self.min_spin = QSpinBox()
        self.min_spin.setRange(0, 59)
        self.min_spin.setSuffix(" 分钟")
        self.sec_spin = QSpinBox()
        self.sec_spin.setRange(0, 59)
        self.sec_spin.setSuffix(" 秒")
        dur_layout = QHBoxLayout()
        dur_layout.addWidget(self.hour_spin)
        dur_layout.addWidget(self.min_spin)
        dur_layout.addWidget(self.sec_spin)
        cfg_form.addRow("测试时长 (0=不限制):", dur_layout)

        self.interval_spin = QDoubleSpinBox()
        self.interval_spin.setRange(0.5, 3600)
        self.interval_spin.setValue(1.0)
        self.interval_spin.setSingleStep(0.5)
        self.interval_spin.setSuffix(" 秒")
        cfg_form.addRow("采样间隔:", self.interval_spin)

        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("▶ 开始")
        self.pause_btn = QPushButton("⏸ 暂停")
        self.stop_btn = QPushButton("■ 停止")
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        for b in [self.start_btn, self.pause_btn, self.stop_btn]:
            b.setMinimumHeight(40)
            btn_layout.addWidget(b)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFormat("%v / %m 秒")
        self.stats_label = QLabel("就绪")

        layout.addWidget(cfg_group)
        layout.addLayout(btn_layout)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.stats_label)
        layout.addStretch()

        self.start_btn.clicked.connect(self._on_start)
        self.pause_btn.clicked.connect(self._on_pause)
        self.stop_btn.clicked.connect(self._on_stop)

    def _on_start(self):
        duration = (self.hour_spin.value() * 3600 +
                    self.min_spin.value() * 60 +
                    self.sec_spin.value())
        self.progress_bar.setMaximum(duration if duration > 0 else 0)
        self.progress_bar.setValue(0)
        self._paused = False
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)
        self.stats_label.setText("运行中...")
        self.start_requested.emit(self.interval_spin.value(), duration)

    def _on_pause(self):
        self._paused = not self._paused
        self.pause_btn.setText("▶ 继续" if self._paused else "⏸ 暂停")
        self.pause_requested.emit(self._paused)

    def _on_stop(self):
        self._paused = False
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("⏸ 暂停")
        self.stop_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.stats_label.setText("已停止")
        self.stop_requested.emit()

    @pyqtSlot(int, int)
    def update_progress(self, elapsed: int, remaining: int):
        if self.progress_bar.maximum() > 0:
            self.progress_bar.setValue(elapsed)

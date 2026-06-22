from typing import List, Dict
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QTextEdit, QSplitter,
    QPushButton, QProgressBar, QSpinBox, QDoubleSpinBox,
)
from PyQt5.QtCore import Qt, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QColor, QFont
from core.variable import Variable


class WorkPage(QWidget):
    """合并了实时监控 + 测试控制的主工作页面（连接按钮由 MainWindow 管理）。"""

    start_requested = pyqtSignal(float, int)
    pause_requested = pyqtSignal(bool)
    stop_requested  = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._paused = False
        self._var_map:  Dict[str, Variable] = {}
        self._var_rows: Dict[str, int]      = {}
        self._build_ui()

    # ── UI 构建 ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(4)
        root.setContentsMargins(8, 6, 8, 6)

        # ── 工具栏：测试参数 + 控制按钮 ─────────────────────────────────
        ctrl_bar = QHBoxLayout()
        ctrl_bar.setSpacing(6)

        self.hour_spin = QSpinBox()
        self.hour_spin.setRange(0, 9999)
        self.hour_spin.setSuffix(" h")
        self.hour_spin.setFixedWidth(72)
        self.min_spin = QSpinBox()
        self.min_spin.setRange(0, 59)
        self.min_spin.setSuffix(" m")
        self.min_spin.setFixedWidth(68)
        self.sec_spin = QSpinBox()
        self.sec_spin.setRange(0, 59)
        self.sec_spin.setSuffix(" s")
        self.sec_spin.setFixedWidth(68)

        self.interval_spin = QDoubleSpinBox()
        self.interval_spin.setRange(0.5, 3600)
        self.interval_spin.setValue(1.0)
        self.interval_spin.setSingleStep(0.5)
        self.interval_spin.setSuffix(" s")
        self.interval_spin.setFixedWidth(80)

        self.start_btn = QPushButton("▶  开始")
        self.pause_btn = QPushButton("⏸  暂停")
        self.stop_btn  = QPushButton("■  停止")
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        for b in [self.start_btn, self.pause_btn, self.stop_btn]:
            b.setFixedWidth(80)

        ctrl_bar.addWidget(QLabel("时长:"))
        ctrl_bar.addWidget(self.hour_spin)
        ctrl_bar.addWidget(self.min_spin)
        ctrl_bar.addWidget(self.sec_spin)
        ctrl_bar.addSpacing(12)
        ctrl_bar.addWidget(QLabel("采样间隔:"))
        ctrl_bar.addWidget(self.interval_spin)
        ctrl_bar.addSpacing(12)
        ctrl_bar.addWidget(self.start_btn)
        ctrl_bar.addWidget(self.pause_btn)
        ctrl_bar.addWidget(self.stop_btn)
        ctrl_bar.addStretch()

        # ── 工具栏 3：进度 ───────────────────────────────────────────────
        prog_bar = QHBoxLayout()
        prog_bar.setSpacing(8)

        self.elapsed_label = QLabel("已运行: 00:00:00")
        self.remain_label  = QLabel("剩余: --")
        self.elapsed_label.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        self.remain_label.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        self.progress_bar  = QProgressBar()
        self.progress_bar.setFormat("%v / %m 秒")
        self.stats_label   = QLabel("就绪")

        prog_bar.addWidget(self.elapsed_label)
        prog_bar.addWidget(self.remain_label)
        prog_bar.addWidget(self.progress_bar, 1)
        prog_bar.addWidget(self.stats_label)

        # ── 主内容区：变量表 + 告警日志 ─────────────────────────────────
        splitter = QSplitter(Qt.Vertical)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["变量名", "当前值", "单位", "低阈值", "高阈值", "状态"])
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Interactive)
        hdr.setStretchLastSection(True)
        hdr.setDefaultSectionSize(120)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.verticalHeader().setVisible(False)

        alarm_widget = QWidget()
        alarm_layout = QVBoxLayout(alarm_widget)
        alarm_layout.setContentsMargins(0, 4, 0, 0)
        alarm_layout.setSpacing(2)
        alarm_layout.addWidget(QLabel("告警日志 (最近 100 条)"))
        self.alarm_log = QTextEdit()
        self.alarm_log.setReadOnly(True)
        self.alarm_log.setStyleSheet(
            "background:#1e2228; color:#f08080; "
            "font-family:Consolas,monospace; font-size:9pt; border-radius:3px;")
        alarm_layout.addWidget(self.alarm_log)

        splitter.addWidget(self.table)
        splitter.addWidget(alarm_widget)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)

        # ── 组装 ─────────────────────────────────────────────────────────
        root.addLayout(ctrl_bar)
        root.addLayout(prog_bar)
        root.addWidget(splitter, 1)

        # 信号连接
        self.start_btn.clicked.connect(self._on_start)
        self.pause_btn.clicked.connect(self._on_pause)
        self.stop_btn.clicked.connect(self._on_stop)

    # ── 测试控制 ─────────────────────────────────────────────────────────────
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
        self.pause_btn.setText("▶  继续" if self._paused else "⏸  暂停")
        self.pause_requested.emit(self._paused)

    def _on_stop(self):
        self._paused = False
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("⏸  暂停")
        self.stop_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.stats_label.setText("已停止")
        self.stop_requested.emit()

    # ── 监控更新（由 TestController 信号调用）────────────────────────────────
    def init_variables(self, variables: List[Variable]):
        self._var_map  = {v.id: v for v in variables}
        self._var_rows = {v.id: i for i, v in enumerate(variables)}
        self.table.setRowCount(len(variables))
        for i, v in enumerate(variables):
            self.table.setItem(i, 0, QTableWidgetItem(v.name))
            self.table.setItem(i, 1, QTableWidgetItem("--"))
            self.table.setItem(i, 2, QTableWidgetItem(v.unit))
            low  = str(v.threshold_low)  if v.threshold_low  is not None else "--"
            high = str(v.threshold_high) if v.threshold_high is not None else "--"
            self.table.setItem(i, 3, QTableWidgetItem(low))
            self.table.setItem(i, 4, QTableWidgetItem(high))
            self.table.setItem(i, 5, QTableWidgetItem("正常"))

    @pyqtSlot(dict)
    def update_values(self, values: Dict[str, float]):
        for var_id, value in values.items():
            row = self._var_rows.get(var_id)
            if row is None:
                continue
            v = self._var_map.get(var_id)
            self.table.item(row, 1).setText(f"{value:.4f}")
            alarm = v.check_threshold(value) if v else None
            if alarm:
                color  = QColor(255, 90, 90)
                status = "低阈值告警" if alarm == "low" else "高阈值告警"
            else:
                color  = QColor(235, 250, 235)
                status = "正常"
            for col in range(6):
                item = self.table.item(row, col)
                if item:
                    item.setBackground(color)
            self.table.item(row, 5).setText(status)

    @pyqtSlot(str, float, str)
    def add_alarm(self, var_id: str, value: float, alarm_type: str):
        ts = datetime.now().strftime("%H:%M:%S")
        # worker 诊断错误（alarm_type 为错误文本，var_id="__error__"）
        if var_id == "__error__":
            self.alarm_log.insertPlainText(f"[{ts}] [ERR] {alarm_type}\n")
            self.alarm_log.ensureCursorVisible()
            return
        v    = self._var_map.get(var_id)
        name = v.name if v else var_id
        direction = "低于低阈值" if alarm_type == "low" else "超过高阈值"
        self.alarm_log.insertPlainText(f"[{ts}] {name} {direction}: {value:.4f}\n")
        doc = self.alarm_log.document()
        if doc.lineCount() > 100:
            cursor = self.alarm_log.textCursor()
            cursor.movePosition(cursor.Start)
            cursor.select(cursor.LineUnderCursor)
            cursor.removeSelectedText()
            cursor.deleteChar()
        self.alarm_log.ensureCursorVisible()

    @pyqtSlot(int, int)
    def update_progress(self, elapsed: int, remaining: int):
        def fmt(s):
            return f"{s//3600:02d}:{(s % 3600)//60:02d}:{s % 60:02d}"
        self.elapsed_label.setText(f"已运行: {fmt(elapsed)}")
        self.remain_label.setText(
            f"剩余: {fmt(remaining)}" if remaining > 0 else "剩余: --")
        if self.progress_bar.maximum() > 0:
            self.progress_bar.setValue(elapsed)


# 向后兼容别名（main_window 用 WorkPage，不再用 MonitorPage）
MonitorPage = WorkPage

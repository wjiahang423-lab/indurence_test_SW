import csv
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                              QComboBox, QPushButton, QTableWidget,
                              QTableWidgetItem, QHeaderView, QDateTimeEdit,
                              QFileDialog, QSplitter, QListWidget,
                              QListWidgetItem)
from PyQt5.QtCore import Qt, QDateTime
from PyQt5.QtGui import QColor
from core.data_recorder import DataRecorder


# 列索引常量
_COL_TIME, _COL_NAME, _COL_VALUE, _COL_UNIT, _COL_LOW, _COL_HIGH, _COL_STATUS = range(7)
_HEADERS = ["时间", "变量名", "值", "单位", "低阈值", "高阈值", "状态"]


class HistoryPage(QWidget):
    def __init__(self, recorder: DataRecorder):
        super().__init__()
        self.recorder    = recorder
        self._var_info   = {}   # var_id → {name, unit, threshold_low, threshold_high}
        self._export_rows = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)

        # ── 查询栏 ───────────────────────────────────────────────────────
        qbar = QHBoxLayout()
        qbar.setSpacing(6)
        self.session_cb = QComboBox()
        self.session_cb.setMinimumWidth(200)
        self.start_dt = QDateTimeEdit(QDateTime.currentDateTime().addSecs(-3600))
        self.end_dt   = QDateTimeEdit(QDateTime.currentDateTime())
        self.start_dt.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.end_dt.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        self.query_btn   = QPushButton("查询")
        self.export_btn  = QPushButton("导出 CSV")
        self.refresh_btn = QPushButton("刷新会话")
        qbar.addWidget(QLabel("会话:"))
        qbar.addWidget(self.session_cb)
        qbar.addWidget(QLabel("开始:"))
        qbar.addWidget(self.start_dt)
        qbar.addWidget(QLabel("结束:"))
        qbar.addWidget(self.end_dt)
        qbar.addWidget(self.query_btn)
        qbar.addWidget(self.export_btn)
        qbar.addWidget(self.refresh_btn)
        qbar.addStretch()

        # ── 左侧变量列表 + 右侧数据表 ───────────────────────────────────
        splitter = QSplitter(Qt.Horizontal)

        self.var_list = QListWidget()
        self.var_list.setMaximumWidth(180)
        self.var_list.setSelectionMode(QListWidget.MultiSelection)

        self.data_table = QTableWidget(0, 7)
        self.data_table.setHorizontalHeaderLabels(_HEADERS)
        hdr = self.data_table.horizontalHeader()
        hdr.setSectionResizeMode(QHeaderView.Interactive)
        hdr.setStretchLastSection(True)
        hdr.setDefaultSectionSize(110)
        self.data_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.data_table.setAlternatingRowColors(True)
        self.data_table.verticalHeader().setVisible(False)
        self.data_table.verticalHeader().setDefaultSectionSize(24)

        splitter.addWidget(self.var_list)
        splitter.addWidget(self.data_table)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        layout.addLayout(qbar)
        layout.addWidget(splitter, 1)

        self.query_btn.clicked.connect(self._query)
        self.export_btn.clicked.connect(self._export)
        self.refresh_btn.clicked.connect(self._refresh_sessions)
        self._refresh_sessions()

    # ── 数据操作 ─────────────────────────────────────────────────────────────
    def _refresh_sessions(self):
        sessions = self.recorder.query_sessions()
        self.session_cb.clear()
        for sid, start, end, dur in sessions:
            label = f"会话{sid}  {start[:16] if start else '?'}"
            self.session_cb.addItem(label, sid)

    def _query(self):
        start = self.start_dt.dateTime().toString("yyyy-MM-ddTHH:mm:ss")
        end   = self.end_dt.dateTime().toString("yyyy-MM-ddTHH:mm:ss")
        selected_ids = [self.var_list.item(i).data(Qt.UserRole)
                        for i in range(self.var_list.count())
                        if self.var_list.item(i).isSelected()]
        if not selected_ids:
            selected_ids = [self.var_list.item(i).data(Qt.UserRole)
                            for i in range(self.var_list.count())]

        all_rows = []
        for var_id in selected_ids:
            info = self._var_info.get(var_id, {})
            rows = self.recorder.query_records(var_id, start, end)
            for ts, val in rows:
                # 状态
                lo = info.get("threshold_low")
                hi = info.get("threshold_high")
                if lo is not None and val < lo:
                    status = "低阈值告警"
                elif hi is not None and val > hi:
                    status = "高阈值告警"
                else:
                    status = "正常"
                all_rows.append((
                    ts,
                    info.get("name", var_id),
                    val,
                    info.get("unit", ""),
                    str(lo) if lo is not None else "--",
                    str(hi) if hi is not None else "--",
                    status,
                ))

        all_rows.sort(key=lambda r: r[0])
        self.data_table.setRowCount(len(all_rows))
        for i, row in enumerate(all_rows):
            ts, name, val, unit, lo, hi, status = row
            alarm = status != "正常"
            bg = QColor(255, 90, 90) if alarm else QColor(235, 250, 235)
            items = [ts, name, f"{val:.4f}", unit, lo, hi, status]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setBackground(bg)
                self.data_table.setItem(i, col, item)
        self._export_rows = all_rows

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "导出 CSV", "history.csv", "CSV Files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(_HEADERS)
            for ts, name, val, unit, lo, hi, status in self._export_rows:
                writer.writerow([ts, name, f"{val:.4f}", unit, lo, hi, status])

    def load_variables(self, variables):
        self.var_list.clear()
        self._var_info = {}
        for v in variables:
            item = QListWidgetItem(v.name)
            item.setData(Qt.UserRole, v.id)
            self.var_list.addItem(item)
            self._var_info[v.id] = {
                "name":          v.name,
                "unit":          v.unit,
                "threshold_low":  v.threshold_low,
                "threshold_high": v.threshold_high,
            }

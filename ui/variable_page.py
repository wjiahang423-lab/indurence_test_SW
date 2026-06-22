import json
from typing import List, Dict
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                              QTableWidget, QTableWidgetItem, QHeaderView,
                              QCheckBox, QFileDialog, QMessageBox, QAbstractItemView)
from PyQt5.QtCore import Qt
from core.variable import Variable
from ui.variable_dialog import VariableDialog

class VariablePage(QWidget):
    def __init__(self):
        super().__init__()
        self._variables: List[Variable] = []
        self._a2l_dict: Dict[str, str] = {}
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        btn_bar = QHBoxLayout()
        self.add_btn = QPushButton("+ 新增变量")
        self.edit_btn = QPushButton("编辑")
        self.del_btn = QPushButton("删除")
        self.load_a2l_btn = QPushButton("加载 A2L 文件")
        btn_bar.addWidget(self.add_btn)
        btn_bar.addWidget(self.edit_btn)
        btn_bar.addWidget(self.del_btn)
        btn_bar.addStretch()
        btn_bar.addWidget(self.load_a2l_btn)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["启用", "名称", "通讯", "协议", "数据类型", "单位", "低阈值", "高阈值"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)

        layout.addLayout(btn_bar)
        layout.addWidget(self.table)

        self.add_btn.clicked.connect(self._add_variable)
        self.edit_btn.clicked.connect(self._edit_variable)
        self.del_btn.clicked.connect(self._del_variable)
        self.load_a2l_btn.clicked.connect(self._load_a2l)
        self.table.doubleClicked.connect(self._edit_variable)

    def _add_variable(self):
        dlg = VariableDialog(a2l_dict=self._a2l_dict, parent=self)
        if dlg.exec_():
            self._variables.append(dlg.get_variable())
            self._refresh_table()

    def _edit_variable(self):
        row = self.table.currentRow()
        if row < 0:
            return
        dlg = VariableDialog(variable=self._variables[row],
                             a2l_dict=self._a2l_dict, parent=self)
        if dlg.exec_():
            self._variables[row] = dlg.get_variable()
            self._refresh_table()

    def _del_variable(self):
        row = self.table.currentRow()
        if row < 0:
            return
        self._variables.pop(row)
        self._refresh_table()

    def _load_a2l(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 A2L 文件", "", "A2L Files (*.a2l *.A2L);;All Files (*)")
        if not path:
            return
        from protocol.a2l_parser import parse_a2l
        try:
            self._a2l_dict = parse_a2l(path)
            QMessageBox.information(self, "成功",
                                    f"已加载 {len(self._a2l_dict)} 个变量")
        except Exception as e:
            QMessageBox.warning(self, "失败", str(e))

    def _refresh_table(self):
        self.table.setRowCount(len(self._variables))
        for i, v in enumerate(self._variables):
            chk = QCheckBox()
            chk.setChecked(v.enabled)
            chk.stateChanged.connect(lambda s, idx=i: self._toggle_enabled(idx, s))
            self.table.setCellWidget(i, 0, chk)
            self.table.setItem(i, 1, QTableWidgetItem(v.name))
            self.table.setItem(i, 2, QTableWidgetItem(v.comm_type))
            self.table.setItem(i, 3, QTableWidgetItem(v.protocol))
            self.table.setItem(i, 4, QTableWidgetItem(v.data_type))
            self.table.setItem(i, 5, QTableWidgetItem(v.unit))
            low = str(v.threshold_low) if v.threshold_low is not None else "-"
            high = str(v.threshold_high) if v.threshold_high is not None else "-"
            self.table.setItem(i, 6, QTableWidgetItem(low))
            self.table.setItem(i, 7, QTableWidgetItem(high))

    def _toggle_enabled(self, idx: int, state: int):
        self._variables[idx].enabled = (state == Qt.Checked)

    def get_variables(self) -> List[Variable]:
        return [v for v in self._variables if v.enabled]

    def get_a2l_dict(self) -> Dict[str, str]:
        return self._a2l_dict

    def get_config(self) -> list:
        return [json.loads(v.to_json()) for v in self._variables]

    def load_config(self, cfg: list):
        self._variables = [Variable(**d) for d in cfg]
        self._refresh_table()

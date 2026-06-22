from typing import Optional, Dict
from PyQt5.QtWidgets import (QDialog, QFormLayout, QVBoxLayout, QHBoxLayout,
                              QLineEdit, QComboBox, QDoubleSpinBox,
                              QPushButton, QGroupBox, QStackedWidget, QWidget,
                              QListWidget, QDialogButtonBox, QCheckBox, QSpinBox,
                              QLabel)
from PyQt5.QtCore import Qt
from core.variable import Variable, PROTOCOLS, COMM_TYPES, DATA_TYPES

class VariableDialog(QDialog):
    def __init__(self, variable: Optional[Variable] = None,
                 a2l_dict: Dict[str, str] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("变量配置")
        self.setMinimumWidth(500)
        self._a2l_dict = a2l_dict or {}
        self._variable = variable
        self._build_ui()
        if variable:
            self._load_variable(variable)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit()
        self.unit_edit = QLineEdit()
        self.data_type_cb = QComboBox()
        self.data_type_cb.addItems(DATA_TYPES)
        self.comm_cb = QComboBox()
        self.comm_cb.addItems(COMM_TYPES)
        self.proto_cb = QComboBox()
        self.proto_cb.addItems(PROTOCOLS)

        form.addRow("变量名:", self.name_edit)
        form.addRow("单位:", self.unit_edit)
        form.addRow("数据类型:", self.data_type_cb)
        form.addRow("通讯类型:", self.comm_cb)
        form.addRow("协议:", self.proto_cb)

        self.param_group = QGroupBox("协议参数")
        self.param_stack = QStackedWidget()
        param_group_layout = QVBoxLayout(self.param_group)
        param_group_layout.addWidget(self.param_stack)

        self._raw_w = self._build_raw_widget()
        self._uds_w = self._build_uds_widget()
        self._xcp_w = self._build_xcp_widget()
        self._modbus_w = self._build_modbus_widget()
        self.param_stack.addWidget(self._raw_w)
        self.param_stack.addWidget(self._uds_w)
        self.param_stack.addWidget(self._xcp_w)
        self.param_stack.addWidget(self._modbus_w)

        thresh_group = QGroupBox("阈值设置（留空表示不检查）")
        thresh_form = QFormLayout(thresh_group)
        self.low_check = QCheckBox("启用低阈值")
        self.low_val = QDoubleSpinBox()
        self.low_val.setRange(-1e9, 1e9)
        self.low_val.setDecimals(4)
        self.high_check = QCheckBox("启用高阈值")
        self.high_val = QDoubleSpinBox()
        self.high_val.setRange(-1e9, 1e9)
        self.high_val.setDecimals(4)
        self.low_val.setEnabled(False)
        self.high_val.setEnabled(False)
        self.low_check.toggled.connect(self.low_val.setEnabled)
        self.high_check.toggled.connect(self.high_val.setEnabled)
        thresh_form.addRow(self.low_check, self.low_val)
        thresh_form.addRow(self.high_check, self.high_val)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(self.param_group)
        layout.addWidget(thresh_group)
        layout.addWidget(buttons)

        self.proto_cb.currentTextChanged.connect(self._on_protocol_changed)
        self._on_protocol_changed(self.proto_cb.currentText())

    @staticmethod
    def _frame_type_combo() -> QComboBox:
        cb = QComboBox()
        cb.addItems(["扩展帧 (29bit)", "标准帧 (11bit)"])
        return cb

    def _build_raw_widget(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.raw_can_id = QLineEdit("0x100")
        self.raw_frame_type = self._frame_type_combo()
        self.raw_start = QSpinBox()
        self.raw_start.setRange(0, 63)
        self.raw_length = QSpinBox()
        self.raw_length.setRange(1, 8)
        self.raw_order = QComboBox()
        self.raw_order.addItems(["big", "little"])
        f.addRow("CAN ID:", self.raw_can_id)
        f.addRow("帧类型:", self.raw_frame_type)
        f.addRow("起始字节:", self.raw_start)
        f.addRow("字节长度:", self.raw_length)
        f.addRow("字节序:", self.raw_order)
        return w

    def _build_uds_widget(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.uds_can_id = QLineEdit("0x7E0")
        self.uds_frame_type = self._frame_type_combo()
        self.uds_did = QLineEdit("0xF187")
        self.uds_offset = QSpinBox()
        self.uds_offset.setRange(0, 255)
        self.uds_length = QSpinBox()
        self.uds_length.setRange(1, 8)
        f.addRow("CAN ID (请求):", self.uds_can_id)
        f.addRow("帧类型:", self.uds_frame_type)
        f.addRow("DID:", self.uds_did)
        f.addRow("字节偏移:", self.uds_offset)
        f.addRow("字节长度:", self.uds_length)
        return w

    def _build_xcp_widget(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.xcp_send_id = QLineEdit("0x6C6")
        self.xcp_recv_id = QLineEdit("0x6C7")
        self.xcp_frame_type = self._frame_type_combo()
        self.xcp_a2l_name = QLineEdit()
        self.xcp_address = QLineEdit()
        self.xcp_pick_btn = QPushButton("从 A2L 选择...")
        f.addRow("CAN ID (发送):", self.xcp_send_id)
        f.addRow("CAN ID (接收):", self.xcp_recv_id)
        f.addRow("帧类型:", self.xcp_frame_type)
        f.addRow("A2L 变量名:", self.xcp_a2l_name)
        f.addRow("地址:", self.xcp_address)
        f.addRow("", self.xcp_pick_btn)
        self.xcp_pick_btn.clicked.connect(self._pick_a2l_var)
        self.xcp_a2l_name.textChanged.connect(self._auto_fill_address)
        return w

    def _build_modbus_widget(self) -> QWidget:
        w = QWidget()
        f = QFormLayout(w)
        self.mb_ip = QLineEdit("192.168.1.1")
        self.mb_port = QSpinBox()
        self.mb_port.setRange(1, 65535)
        self.mb_port.setValue(502)
        self.mb_unit = QSpinBox()
        self.mb_unit.setRange(1, 247)
        self.mb_reg = QSpinBox()
        self.mb_reg.setRange(0, 65535)
        self.mb_count = QSpinBox()
        self.mb_count.setRange(1, 125)
        f.addRow("IP:", self.mb_ip)
        f.addRow("端口:", self.mb_port)
        f.addRow("Unit ID:", self.mb_unit)
        f.addRow("寄存器地址:", self.mb_reg)
        f.addRow("寄存器数量:", self.mb_count)
        return w

    def _on_protocol_changed(self, proto: str):
        idx = PROTOCOLS.index(proto) if proto in PROTOCOLS else 0
        self.param_stack.setCurrentIndex(idx)

    def _pick_a2l_var(self):
        if not self._a2l_dict:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("选择 A2L 变量")
        dlg.resize(400, 500)
        v_layout = QVBoxLayout(dlg)
        lst = QListWidget()
        lst.addItems(sorted(self._a2l_dict.keys()))
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        v_layout.addWidget(lst)
        v_layout.addWidget(btns)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        if dlg.exec_() and lst.currentItem():
            name = lst.currentItem().text()
            self.xcp_a2l_name.setText(name)
            self.xcp_address.setText(self._a2l_dict.get(name, ""))
            if not self.name_edit.text():
                self.name_edit.setText(name)

    def _auto_fill_address(self, name: str):
        addr = self._a2l_dict.get(name, "")
        if addr:
            self.xcp_address.setText(addr)

    def _load_variable(self, v: Variable):
        self.name_edit.setText(v.name)
        self.unit_edit.setText(v.unit)
        self.data_type_cb.setCurrentText(v.data_type)
        self.comm_cb.setCurrentText(v.comm_type)
        self.proto_cb.setCurrentText(v.protocol)
        p = v.params
        if v.protocol == "Raw":
            self.raw_can_id.setText(p.get("can_id", "0x100"))
            self.raw_frame_type.setCurrentIndex(0 if p.get("extended", True) else 1)
            self.raw_start.setValue(p.get("start_byte", 0))
            self.raw_length.setValue(p.get("length", 2))
            self.raw_order.setCurrentText(p.get("byte_order", "big"))
        elif v.protocol == "UDS":
            self.uds_can_id.setText(p.get("can_id", "0x7E0"))
            self.uds_frame_type.setCurrentIndex(0 if p.get("extended", True) else 1)
            self.uds_did.setText(p.get("did", "0xF187"))
            self.uds_offset.setValue(p.get("byte_offset", 0))
            self.uds_length.setValue(p.get("length", 2))
        elif v.protocol == "XCP":
            self.xcp_send_id.setText(p.get("can_id_send", "0x6C6"))
            self.xcp_recv_id.setText(p.get("can_id_recv", "0x6C7"))
            self.xcp_frame_type.setCurrentIndex(0 if p.get("extended", True) else 1)
            self.xcp_a2l_name.setText(p.get("a2l_name", ""))
            self.xcp_address.setText(p.get("address", ""))
        elif v.protocol == "Modbus":
            self.mb_ip.setText(p.get("ip", "192.168.1.1"))
            self.mb_port.setValue(p.get("port", 502))
            self.mb_unit.setValue(p.get("unit_id", 1))
            self.mb_reg.setValue(p.get("register_addr", 0))
            self.mb_count.setValue(p.get("register_count", 1))
        if v.threshold_low is not None:
            self.low_check.setChecked(True)
            self.low_val.setValue(v.threshold_low)
        if v.threshold_high is not None:
            self.high_check.setChecked(True)
            self.high_val.setValue(v.threshold_high)

    def get_variable(self) -> Variable:
        proto = self.proto_cb.currentText()
        v = Variable(
            name=self.name_edit.text() or "未命名",
            comm_type=self.comm_cb.currentText(),
            protocol=proto,
            params=self._collect_params(proto),
            data_type=self.data_type_cb.currentText(),
            unit=self.unit_edit.text(),
            threshold_low=self.low_val.value() if self.low_check.isChecked() else None,
            threshold_high=self.high_val.value() if self.high_check.isChecked() else None,
        )
        # 编辑已有变量时保留原 ID，否则 default_factory 已生成新 UUID
        if self._variable:
            v.id = self._variable.id
        return v

    def _collect_params(self, proto: str) -> dict:
        if proto == "Raw":
            return {"can_id": self.raw_can_id.text(),
                    "extended": self.raw_frame_type.currentIndex() == 0,
                    "start_byte": self.raw_start.value(),
                    "length": self.raw_length.value(),
                    "byte_order": self.raw_order.currentText()}
        if proto == "UDS":
            return {"can_id": self.uds_can_id.text(),
                    "extended": self.uds_frame_type.currentIndex() == 0,
                    "did": self.uds_did.text(),
                    "byte_offset": self.uds_offset.value(),
                    "length": self.uds_length.value()}
        if proto == "XCP":
            return {"can_id_send": self.xcp_send_id.text(),
                    "can_id_recv": self.xcp_recv_id.text(),
                    "extended": self.xcp_frame_type.currentIndex() == 0,
                    "a2l_name": self.xcp_a2l_name.text(),
                    "address": self.xcp_address.text()}
        if proto == "Modbus":
            return {"ip": self.mb_ip.text(),
                    "port": self.mb_port.value(),
                    "unit_id": self.mb_unit.value(),
                    "register_addr": self.mb_reg.value(),
                    "register_count": self.mb_count.value()}
        return {}

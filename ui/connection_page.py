from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                              QLabel, QComboBox, QLineEdit, QPushButton,
                              QSpinBox, QFormLayout, QRadioButton)
from PyQt5.QtCore import Qt, QTimer

class ConnectionPage(QWidget):
    def __init__(self):
        super().__init__()
        self._can_comm = None
        self._eth_comm = None
        self._build_ui()

    def _build_ui(self):
        layout = QHBoxLayout(self)

        # CAN 配置
        can_group = QGroupBox("CAN 通讯")
        can_form = QFormLayout(can_group)
        self.can_backend = QComboBox()
        self.can_backend.addItems(["PCAN", "Vector", "Kvaser", "SocketCAN", "Virtual"])
        self.can_channel = QLineEdit("PCAN_USBBUS1")
        self.can_bitrate = QComboBox()
        self.can_bitrate.addItems(["125000", "250000", "500000", "1000000"])
        self.can_bitrate.setCurrentText("500000")
        self.can_fd_cb = QComboBox()
        self.can_fd_cb.addItems(["标准CAN", "CAN FD"])
        self.can_fd_preset_label = QLabel("FD 时序预设:")
        self.can_fd_preset = QComboBox()
        from comm.can_comm import FD_PRESETS
        self.can_fd_preset.addItems(list(FD_PRESETS.keys()))
        self.can_connect_btn = QPushButton("连接")
        self.can_status = QLabel("● 未连接")
        self.can_status.setStyleSheet("color: gray")
        can_form.addRow("硬件:", self.can_backend)
        can_form.addRow("通道:", self.can_channel)
        can_form.addRow("模式:", self.can_fd_cb)
        can_form.addRow("仲裁段波特率:", self.can_bitrate)
        can_form.addRow(self.can_fd_preset_label, self.can_fd_preset)
        can_form.addRow(self.can_connect_btn, self.can_status)
        self.can_connect_btn.clicked.connect(self._toggle_can)
        self.can_fd_cb.currentTextChanged.connect(self._on_fd_mode_changed)
        self._on_fd_mode_changed(self.can_fd_cb.currentText())

        # 以太网配置
        eth_group = QGroupBox("以太网通讯")
        eth_form = QFormLayout(eth_group)
        self.eth_ip = QLineEdit("192.168.1.1")
        self.eth_port = QSpinBox()
        self.eth_port.setRange(1, 65535)
        self.eth_port.setValue(5555)
        self.eth_tcp = QRadioButton("TCP")
        self.eth_udp = QRadioButton("UDP")
        self.eth_tcp.setChecked(True)
        proto_layout = QHBoxLayout()
        proto_layout.addWidget(self.eth_tcp)
        proto_layout.addWidget(self.eth_udp)
        self.eth_timeout = QSpinBox()
        self.eth_timeout.setRange(1, 30)
        self.eth_timeout.setValue(2)
        self.eth_timeout.setSuffix(" 秒")
        self.eth_connect_btn = QPushButton("连接")
        self.eth_status = QLabel("● 未连接")
        self.eth_status.setStyleSheet("color: gray")
        eth_form.addRow("IP 地址:", self.eth_ip)
        eth_form.addRow("端口:", self.eth_port)
        eth_form.addRow("协议:", proto_layout)
        eth_form.addRow("超时:", self.eth_timeout)
        eth_form.addRow(self.eth_connect_btn, self.eth_status)
        self.eth_connect_btn.clicked.connect(self._toggle_eth)

        layout.addWidget(can_group)
        layout.addWidget(eth_group)
        layout.addStretch()

    def _on_fd_mode_changed(self, mode: str):
        is_fd = (mode == "CAN FD")
        self.can_bitrate.setVisible(not is_fd)
        self.can_fd_preset_label.setVisible(is_fd)
        self.can_fd_preset.setVisible(is_fd)

    def _toggle_can(self):
        from comm.can_comm import CANComm
        if self._can_comm and self._can_comm.is_connected:
            self._can_comm.disconnect()
            self._can_comm = None
            self.can_status.setText("● 未连接")
            self.can_status.setStyleSheet("color: gray")
            self.can_connect_btn.setText("连接")
        else:
            fd = self.can_fd_cb.currentText() == "CAN FD"
            from comm.can_comm import FD_PRESETS
            fd_params = FD_PRESETS.get(self.can_fd_preset.currentText())
            self._can_comm = CANComm(
                backend=self.can_backend.currentText(),
                channel=self.can_channel.text(),
                bitrate=int(self.can_bitrate.currentText()),
                fd=fd,
                fd_params=fd_params,
            )
            ok = self._can_comm.connect()
            if ok:
                self.can_status.setText("● 已连接")
                self.can_status.setStyleSheet("color: green")
                self.can_connect_btn.setText("断开")
            else:
                self.can_status.setText("● 连接失败")
                self.can_status.setStyleSheet("color: red")

    def _toggle_eth(self):
        from comm.eth_comm import EthernetComm
        if self._eth_comm and self._eth_comm.is_connected:
            self._eth_comm.disconnect()
            self._eth_comm = None
            self.eth_status.setText("● 未连接")
            self.eth_status.setStyleSheet("color: gray")
            self.eth_connect_btn.setText("连接")
        else:
            mode = "TCP" if self.eth_tcp.isChecked() else "UDP"
            self._eth_comm = EthernetComm(
                ip=self.eth_ip.text(),
                port=self.eth_port.value(),
                mode=mode,
                timeout=self.eth_timeout.value()
            )
            ok = self._eth_comm.connect()
            if ok:
                self.eth_status.setText("● 已连接")
                self.eth_status.setStyleSheet("color: green")
                self.eth_connect_btn.setText("断开")
            else:
                self.eth_status.setText("● 连接失败")
                self.eth_status.setStyleSheet("color: red")

    def get_comms(self) -> dict:
        return {"CAN": self._can_comm, "Ethernet": self._eth_comm}

    def get_config(self) -> dict:
        return {
            "can_backend": self.can_backend.currentText(),
            "can_channel": self.can_channel.text(),
            "can_bitrate": self.can_bitrate.currentText(),
            "can_fd": self.can_fd_cb.currentText(),
            "can_fd_preset": self.can_fd_preset.currentText(),
            "eth_ip": self.eth_ip.text(),
            "eth_port": self.eth_port.value(),
            "eth_mode": "TCP" if self.eth_tcp.isChecked() else "UDP",
            "eth_timeout": self.eth_timeout.value(),
        }

    def load_config(self, cfg: dict):
        if not cfg:
            return
        self.can_backend.setCurrentText(cfg.get("can_backend", "PCAN"))
        self.can_channel.setText(cfg.get("can_channel", "PCAN_USBBUS1"))
        self.can_bitrate.setCurrentText(str(cfg.get("can_bitrate", "500000")))
        self.can_fd_cb.setCurrentText(cfg.get("can_fd", "标准CAN"))
        if cfg.get("can_fd_preset"):
            self.can_fd_preset.setCurrentText(cfg["can_fd_preset"])
        self.eth_ip.setText(cfg.get("eth_ip", "192.168.1.1"))
        self.eth_port.setValue(int(cfg.get("eth_port", 5555)))
        if cfg.get("eth_mode") == "UDP":
            self.eth_udp.setChecked(True)
        self.eth_timeout.setValue(int(cfg.get("eth_timeout", 2)))

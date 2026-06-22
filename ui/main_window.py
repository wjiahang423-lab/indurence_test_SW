import json
from pathlib import Path
from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QLabel, QDialog, QVBoxLayout,
    QDialogButtonBox, QWidget, QHBoxLayout, QPushButton, QFrame,
    QAction, QFileDialog, QMessageBox,
)
from PyQt5.QtCore import Qt
from ui.connection_page import ConnectionPage
from ui.variable_page import VariablePage
from ui.monitor_page import WorkPage
from ui.history_page import HistoryPage
from core.data_recorder import DataRecorder

CONFIG_PATH = Path(__file__).parent.parent / "data" / "config.json"


class _PageDialog(QDialog):
    """将任意 QWidget 包裹为模态对话框。关闭时 reparent 到 None 防止销毁。"""
    def __init__(self, title: str, page, parent=None):
        super().__init__(parent)
        self._page = page
        self.setWindowTitle(title)
        self.resize(720, 540)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        layout.addWidget(page)
        btn = QDialogButtonBox(QDialogButtonBox.Close)
        btn.rejected.connect(self.accept)
        layout.addWidget(btn)
        # finished 信号覆盖所有关闭路径（accept/reject/X 按钮）
        self.finished.connect(self._detach)

    def _detach(self):
        if self._page is not None:
            self._page.setParent(None)
            self._page = None


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("耐久测试上位机 v1.0")
        self.resize(1280, 820)

        self.recorder = DataRecorder()
        self.recorder.open()
        self._runner      = None
        self._config_path = CONFIG_PATH   # 当前工程文件路径
        self._can_conn    = False         # CAN 已连接
        self._eth_conn    = False         # ETH 已连接

        self.conn_page    = ConnectionPage()
        self.var_page     = VariablePage()
        self.history_page = HistoryPage(self.recorder)
        self.work_page    = WorkPage()

        # ── 菜单栏 ──────────────────────────────────────────────────────
        self._build_menubar()

        # ── 主标签页 ────────────────────────────────────────────────────
        self._tabs = QTabWidget()
        self._tabs.addTab(self.work_page,    "监控与控制")
        self._tabs.addTab(self.history_page, "历史数据")
        self.setCentralWidget(self._tabs)

        # ── Tab 右上角：连接按钮 + 设置按钮（同一行） ───────────────────
        self._tabs.setCornerWidget(self._build_corner(), Qt.TopRightCorner)

        # 状态栏
        self.status_label = QLabel("就绪")
        self.statusBar().addWidget(self.status_label)

        # WorkPage 信号
        self.work_page.start_requested.connect(self._start_test)
        self.work_page.pause_requested.connect(self._pause_test)
        self.work_page.stop_requested.connect(self._stop_test)

        # 开始按钮初始禁用，直到有变量且通讯已连接
        self.work_page.start_btn.setEnabled(False)

        self._load_config(self._config_path)

    # ── 菜单栏 ───────────────────────────────────────────────────────────────
    def _build_menubar(self):
        mb = self.menuBar()
        file_menu = mb.addMenu("文件(&F)")
        file_menu.addAction("新建工程(&N)", self._new_project)
        file_menu.addAction("打开工程(&O)...", self._open_project)
        file_menu.addSeparator()
        file_menu.addAction("保存(&S)", self._save_project)
        file_menu.addAction("另存为(&A)...", self._save_project_as)

        setting_menu = mb.addMenu("设置(&T)")
        setting_menu.addAction("连接配置...", self._open_conn_dialog)
        setting_menu.addAction("变量管理...", self._open_var_dialog)

    def _new_project(self):
        if self._runner:
            QMessageBox.warning(self, "提示", "请先停止当前测试")
            return
        ret = QMessageBox.question(self, "新建工程",
                                   "新建工程将清除当前所有配置，是否继续？",
                                   QMessageBox.Yes | QMessageBox.No)
        if ret != QMessageBox.Yes:
            return
        self.conn_page.load_config({})
        self.var_page.load_config([])
        self._config_path = CONFIG_PATH
        self._apply_variables()
        self.setWindowTitle("耐久测试上位机 v1.0 — 新建工程")
        self.status_label.setText("新建工程就绪，请配置变量后保存")

    def _open_project(self):
        if self._runner:
            QMessageBox.warning(self, "提示", "请先停止当前测试")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "打开工程", str(CONFIG_PATH.parent),
            "JSON 配置文件 (*.json);;所有文件 (*)")
        if not path:
            return
        self._load_config(Path(path))
        self._config_path = Path(path)
        self.setWindowTitle(f"耐久测试上位机 v1.0 — {Path(path).name}")
        self.status_label.setText(f"已加载: {path}")

    def _save_project(self):
        self._save_config(self._config_path)
        self.status_label.setText(f"已保存: {self._config_path}")

    def _save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "另存为", str(self._config_path),
            "JSON 配置文件 (*.json);;所有文件 (*)")
        if not path:
            return
        self._config_path = Path(path)
        self._save_config(self._config_path)
        self.setWindowTitle(f"耐久测试上位机 v1.0 — {Path(path).name}")
        self.status_label.setText(f"已保存: {path}")

    # ── 运行就绪判断 ─────────────────────────────────────────────────────────
    def _update_run_ready(self):
        has_vars = bool(self.var_page.get_variables())
        has_comm = self._can_conn or self._eth_conn
        self.work_page.start_btn.setEnabled(
            has_vars and has_comm and self._runner is None)

    def _apply_variables(self):
        """加载/编辑变量后立即刷新监控页面，并重算运行就绪状态。"""
        variables = self.var_page.get_variables()
        self.work_page.init_variables(variables)
        self.history_page.load_variables(variables)
        self._update_run_ready()

    # ── 右上角 cornerWidget ──────────────────────────────────────────────────
    def _build_corner(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 2, 6, 2)
        lay.setSpacing(5)

        # CAN
        self.can_connect_btn = QPushButton("连接 CAN")
        self.can_connect_btn.setFixedHeight(24)
        self.can_status_lbl  = QLabel("● 未连接")
        self.can_status_lbl.setStyleSheet("color:#888888;")

        # 分割线
        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        sep.setStyleSheet("color:#c0cad8;")

        # ETH
        self.eth_connect_btn = QPushButton("连接 ETH")
        self.eth_connect_btn.setFixedHeight(24)
        self.eth_status_lbl  = QLabel("● 未连接")
        self.eth_status_lbl.setStyleSheet("color:#888888;")

        lay.addWidget(self.can_connect_btn)
        lay.addWidget(self.can_status_lbl)
        lay.addWidget(sep)
        lay.addWidget(self.eth_connect_btn)
        lay.addWidget(self.eth_status_lbl)

        self.can_connect_btn.clicked.connect(self._toggle_can)
        self.eth_connect_btn.clicked.connect(self._toggle_eth)
        return w

    # ── 连接/断开 ────────────────────────────────────────────────────────────
    def _toggle_can(self):
        self.conn_page._toggle_can()
        txt   = self.conn_page.can_status.text()
        style = self.conn_page.can_status.styleSheet()
        self.can_status_lbl.setText(txt)
        self.can_status_lbl.setStyleSheet(style)
        connected = "已连接" in txt
        self.can_connect_btn.setText("断开 CAN" if connected else "连接 CAN")
        self._can_conn = connected
        self._update_run_ready()

    def _toggle_eth(self):
        self.conn_page._toggle_eth()
        txt   = self.conn_page.eth_status.text()
        style = self.conn_page.eth_status.styleSheet()
        self.eth_status_lbl.setText(txt)
        self.eth_status_lbl.setStyleSheet(style)
        connected = "已连接" in txt
        self.eth_connect_btn.setText("断开 ETH" if connected else "连接 ETH")
        self._eth_conn = connected
        self._update_run_ready()

    # ── 设置弹窗 ─────────────────────────────────────────────────────────────
    def _open_conn_dialog(self):
        _PageDialog("连接配置", self.conn_page, self).exec_()

    def _open_var_dialog(self):
        dlg = _PageDialog("变量管理", self.var_page, self)
        dlg.finished.connect(self._apply_variables)
        dlg.exec_()

    # ── 测试流程 ─────────────────────────────────────────────────────────────
    def _start_test(self, interval: float, duration: int):
        from core.test_runner import TestController
        comms    = self.conn_page.get_comms()
        variables = self.var_page.get_variables()
        a2l_dict  = self.var_page.get_a2l_dict()
        # 双重保护（正常情况下按钮已被禁用）
        if not variables:
            self.status_label.setText("请先配置变量")
            self.work_page._on_stop()
            return
        if not (self._can_conn or self._eth_conn):
            self.status_label.setText("请先建立通讯连接")
            self.work_page._on_stop()
            return
        self._runner = TestController(self)
        self._runner.data_updated.connect(self.work_page.update_values)
        self._runner.alarm_triggered.connect(self.work_page.add_alarm)
        self._runner.progress_updated.connect(self.work_page.update_progress)
        self._runner.status_message.connect(self.status_label.setText)
        self._runner.test_finished.connect(self.work_page._on_stop)
        self._runner.test_finished.connect(self._update_run_ready)
        self._runner.can_reconnected.connect(self._on_can_reconnected)
        self._runner.start(variables, comms, self.recorder,
                           interval, duration, a2l_dict)
        self.work_page.start_btn.setEnabled(False)
        self.status_label.setText("测试运行中...")

    def _pause_test(self, paused: bool):
        if self._runner:
            self._runner.pause() if paused else self._runner.resume()

    def _stop_test(self):
        if self._runner:
            self._runner.stop()
            self._runner = None
        self.status_label.setText("测试已停止")
        self._update_run_ready()

    def _on_can_reconnected(self, ok: bool):
        """worker 退出后 CAN 自动重连，同步更新角落按钮状态。"""
        self._can_conn = ok
        if ok:
            self.can_status_lbl.setText("● 已连接")
            self.can_status_lbl.setStyleSheet("color:green;")
            self.can_connect_btn.setText("断开 CAN")
        else:
            self.can_status_lbl.setText("● 重连失败")
            self.can_status_lbl.setStyleSheet("color:red;")
            self.can_connect_btn.setText("连接 CAN")

    # ── 配置持久化 ───────────────────────────────────────────────────────────
    def _load_config(self, path: Path):
        if path.exists():
            try:
                cfg = json.loads(path.read_text(encoding="utf-8"))
                self.conn_page.load_config(cfg.get("connection", {}))
                self.var_page.load_config(cfg.get("variables", []))
                self._apply_variables()
            except Exception as e:
                self.status_label.setText(f"加载配置失败: {e}")

    def _save_config(self, path: Path):
        cfg = {
            "connection": self.conn_page.get_config(),
            "variables":  self.var_page.get_config(),
        }
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    def closeEvent(self, event):
        self._stop_test()
        self._save_config(self._config_path)
        self.recorder.close()
        event.accept()

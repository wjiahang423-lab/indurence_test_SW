import json
import multiprocessing
from typing import List, Dict, Optional
from PyQt5.QtCore import QObject, QTimer, pyqtSignal
from core.variable import Variable
from core.data_recorder import DataRecorder


class TestController(QObject):
    """独立进程采集 + QTimer 轮询，替代 QThread"""

    data_updated     = pyqtSignal(dict)
    alarm_triggered  = pyqtSignal(str, float, str)
    progress_updated = pyqtSignal(int, int)
    status_message   = pyqtSignal(str)
    test_finished    = pyqtSignal()
    can_reconnected  = pyqtSignal(bool)   # worker 退出后重连 CAN 的结果

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process:    Optional[multiprocessing.Process] = None
        self._data_queue: Optional[multiprocessing.Queue]   = None
        self._cmd_queue:  Optional[multiprocessing.Queue]   = None
        self._recorder:   Optional[DataRecorder]            = None
        self._can_comm    = None   # 保存引用，stop 后重连用
        self._poll_timer  = QTimer(self)
        self._poll_timer.timeout.connect(self._poll)

    def start(self, variables: List[Variable], comms: dict,
              recorder: DataRecorder, interval: float, duration: int,
              a2l_dict: Dict = None):
        self._recorder = recorder
        recorder.start_session(duration)
        recorder.save_variables(variables)

        can_comm = comms.get("CAN")
        can_config = {"enabled": False}
        self._can_comm = None
        if can_comm and can_comm.is_connected:
            from comm.can_comm import BACKEND_MAP
            can_config = {
                "enabled":   True,
                "interface": BACKEND_MAP.get(can_comm.backend, "pcan"),
                "channel":   can_comm.channel,
                "bitrate":   can_comm.bitrate,
                "fd":        can_comm.fd,
                "fd_params": can_comm.fd_params,
            }
            # 主进程断开，让 worker 独占通道；保存引用供 stop 后重连
            self._can_comm = can_comm
            can_comm.disconnect()

        variables_data = []
        for v in variables:
            if not v.enabled:
                continue
            d = json.loads(v.to_json())
            if a2l_dict:
                d["_a2l_dict"] = a2l_dict
            variables_data.append(d)

        self._data_queue = multiprocessing.Queue()
        self._cmd_queue  = multiprocessing.Queue()

        from core.comm_worker import worker_main
        self._process = multiprocessing.Process(
            target=worker_main,
            args=(can_config, variables_data,
                  max(0.5, interval), duration,
                  self._data_queue, self._cmd_queue),
            daemon=True,
        )
        self._process.start()
        self._poll_timer.start(100)

    def pause(self):
        if self._cmd_queue:
            self._cmd_queue.put("pause")

    def resume(self):
        if self._cmd_queue:
            self._cmd_queue.put("resume")

    def stop(self):
        self._poll_timer.stop()
        if self._cmd_queue:
            self._cmd_queue.put("stop")
        if self._process and self._process.is_alive():
            self._process.join(timeout=3)
            if self._process.is_alive():
                self._process.terminate()
        # worker 已释放 CAN 通道，主进程重新连接
        if self._can_comm is not None:
            ok = self._can_comm.connect()
            self.can_reconnected.emit(ok)
            self._can_comm = None
        if self._recorder:
            self._recorder.end_session()
        self._process    = None
        self._data_queue = None
        self._cmd_queue  = None

    def _poll(self):
        if not self._data_queue:
            return
        while True:
            try:
                msg = self._data_queue.get_nowait()
            except Exception:
                break
            mtype = msg.get("type")
            if mtype == "data":
                values = msg["values"]
                self.status_message.emit(f"收到数据: {len(values)} 个变量")
                if self._recorder:
                    for var_id, val in values.items():
                        self._recorder.record(var_id, val)
                self.data_updated.emit(values)
            elif mtype == "alarm":
                if self._recorder:
                    self._recorder.record_alarm(
                        msg["var_id"], msg["value"], msg["alarm_type"])
                self.alarm_triggered.emit(
                    msg["var_id"], msg["value"], msg["alarm_type"])
            elif mtype == "progress":
                self.progress_updated.emit(msg["elapsed"], msg["remaining"])
            elif mtype == "finished":
                self.test_finished.emit()
                self.stop()
            elif mtype == "error":
                self.status_message.emit(msg["msg"])
                self.alarm_triggered.emit("__error__", 0.0, msg["msg"])

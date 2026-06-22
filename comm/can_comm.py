from typing import Optional, Tuple, List, Dict

BACKEND_MAP = {
    "PCAN":      "pcan",
    "Vector":    "vector",
    "Kvaser":    "kvaser",
    "SocketCAN": "socketcan",
    "Virtual":   "virtual",
}

# 常用 CAN FD 时序预设（仲裁段波特率 / 数据段波特率）
FD_PRESETS: Dict[str, dict] = {
    "500K/2M  (f_clock=40M)": dict(
        f_clock=40_000_000,
        nom_brp=5, nom_tseg1=11, nom_tseg2=4, nom_sjw=1,
        data_brp=4, data_tseg1=3, data_tseg2=1, data_sjw=1,
    ),
    "500K/2M  (f_clock=80M)": dict(
        f_clock_mhz=80,
        nom_brp=2, nom_tseg1=63, nom_tseg2=16, nom_sjw=16,
        data_brp=4, data_tseg1=15, data_tseg2=4, data_sjw=4,
    ),
    "500K/4M  (f_clock=80M)": dict(
        f_clock_mhz=80,
        nom_brp=2, nom_tseg1=63, nom_tseg2=16, nom_sjw=16,
        data_brp=2, data_tseg1=15, data_tseg2=4, data_sjw=4,
    ),
    "1M/4M    (f_clock=80M)": dict(
        f_clock_mhz=80,
        nom_brp=1, nom_tseg1=63, nom_tseg2=16, nom_sjw=16,
        data_brp=2, data_tseg1=15, data_tseg2=4, data_sjw=4,
    ),
    "250K/2M  (f_clock=80M)": dict(
        f_clock_mhz=80,
        nom_brp=4, nom_tseg1=63, nom_tseg2=16, nom_sjw=16,
        data_brp=4, data_tseg1=15, data_tseg2=4, data_sjw=4,
    ),
}

def get_available_backends() -> List[str]:
    return list(BACKEND_MAP.keys())

class CANComm:
    def __init__(self, backend: str = "PCAN", channel: str = "PCAN_USBBUS1",
                 bitrate: int = 500000, fd: bool = False,
                 fd_params: Dict = None):
        self.backend = backend
        self.channel = channel
        self.bitrate = bitrate
        self.fd = fd
        self.fd_params = fd_params or FD_PRESETS["500K/2M  (f_clock=40M)"]
        self._bus = None

    def connect(self) -> bool:
        try:
            import can
            interface = BACKEND_MAP.get(self.backend, "pcan")
            if self.fd:
                self._bus = can.Bus(
                    interface=interface,
                    channel=self.channel,
                    fd=True,
                    **self.fd_params,
                )
            else:
                self._bus = can.Bus(
                    interface=interface,
                    channel=self.channel,
                    bitrate=self.bitrate,
                    fd=False,
                )
            return True
        except Exception as e:
            print(f"[CANComm] connect failed: {e}")
            return False

    def disconnect(self):
        if self._bus:
            try:
                self._bus.shutdown()
            except Exception:
                pass
            self._bus = None

    def send(self, can_id: int, data: bytes, is_fd: bool = False) -> bool:
        if not self._bus:
            return False
        try:
            import can
            msg = can.Message(arbitration_id=can_id, data=data, is_fd=is_fd)
            self._bus.send(msg)
            return True
        except Exception as e:
            print(f"[CANComm] send failed: {e}")
            return False

    def recv(self, timeout: float = 0.1) -> Optional[Tuple[int, bytes]]:
        if not self._bus:
            return None
        try:
            msg = self._bus.recv(timeout=timeout)
            if msg and not msg.is_error_frame:
                return msg.arbitration_id, bytes(msg.data)
            return None
        except Exception:
            return None

    @property
    def is_connected(self) -> bool:
        return self._bus is not None

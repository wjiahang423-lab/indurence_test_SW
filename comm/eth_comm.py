import socket
from typing import Optional
from comm.base_comm import BaseComm

class EthernetComm(BaseComm):
    def __init__(self, ip: str, port: int, mode: str = "TCP", timeout: float = 2.0):
        self.ip = ip
        self.port = port
        self.mode = mode.upper()
        self.timeout = timeout
        self._sock: Optional[socket.socket] = None

    def connect(self) -> bool:
        try:
            if self.mode == "TCP":
                self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            else:
                self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._sock.settimeout(self.timeout)
            self._sock.connect((self.ip, self.port))
            return True
        except OSError as e:
            print(f"[EthernetComm] connect failed: {e}")
            self._sock = None
            return False

    def disconnect(self):
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def send(self, data: bytes) -> bool:
        if not self._sock:
            return False
        try:
            self._sock.sendall(data)
            return True
        except OSError:
            return False

    def recv(self, timeout: float = 1.0) -> Optional[bytes]:
        if not self._sock:
            return None
        try:
            self._sock.settimeout(timeout)
            return self._sock.recv(4096)
        except (OSError, socket.timeout):
            return None

    @property
    def is_connected(self) -> bool:
        return self._sock is not None

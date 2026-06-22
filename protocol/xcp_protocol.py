import struct
from typing import Optional, Dict
from protocol.base_protocol import BaseProtocol
from core.variable import Variable

_LENGTH_MAP = {"uint8":1,"int8":1,"uint16":2,"int16":2,
               "uint32":4,"int32":4,"float32":4,"float64":8}
_FMT_MAP = {"uint8":"B","int8":"b","uint16":"H","int16":"h",
            "uint32":"I","int32":"i","float32":"f","float64":"d"}

class XCPProtocol(BaseProtocol):
    """XCP over CAN / Ethernet"""

    def __init__(self, comm, a2l_dict: Dict[str, str] = None):
        self.comm = comm
        self.a2l_dict = a2l_dict or {}
        self._send_id = 0
        self._recv_id = 0

    def _get_ids(self, variable: Variable):
        p = variable.params
        self._send_id = int(p.get("can_id_send", "0x6C6"), 16)
        self._recv_id = int(p.get("can_id_recv", "0x6C7"), 16)

    def _send_cmd(self, data: list, variable: Variable) -> Optional[bytes]:
        payload = bytes(data + [0] * max(0, 8 - len(data)))
        if variable.comm_type == "CAN":
            self.comm.send(self._send_id, payload)
            for _ in range(100000):
                result = self.comm.recv(timeout=0.001)
                if result and result[0] == self._recv_id:
                    return bytes(result[1])
        else:
            self.comm.send(payload)
            return self.comm.recv(timeout=1.0)
        return None

    def _connect(self, variable: Variable) -> bool:
        resp = self._send_cmd([0xFF, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00], variable)
        return resp is not None and len(resp) > 0 and resp[0] == 0xFF

    def _set_mta(self, address: int, variable: Variable) -> bool:
        addr_bytes = list(struct.pack("<I", address))
        resp = self._send_cmd([0xF6, 0x00, 0x00, 0x00] + addr_bytes, variable)
        return resp is not None and resp[0] == 0xFF

    def read(self, variable: Variable) -> Optional[float]:
        p = variable.params
        a2l_name = p.get("a2l_name", "")
        addr_str = p.get("address", "") or self.a2l_dict.get(a2l_name, "")
        if not addr_str:
            return None
        address = int(addr_str, 16)
        length = _LENGTH_MAP.get(variable.data_type, 4)
        fmt = _FMT_MAP.get(variable.data_type, "f")

        self._get_ids(variable)

        # CONNECT (0xFF)
        if not self._connect(variable):
            return None

        # SHORT_UPLOAD (0xF4): [0xF4, num_bytes, addr_ext, 0x00, addr(LE 4B)]
        addr_bytes = list(struct.pack("<I", address))
        resp = self._send_cmd(
            [0xF4, length, 0x00, 0x00] + addr_bytes, variable
        )
        if resp is None or resp[0] != 0xFF:
            return None
        raw = bytes(resp[1: 1 + length])
        if len(raw) < length:
            return None
        return float(struct.unpack("<" + fmt, raw)[0])

    def write(self, variable: Variable, value: float) -> bool:
        return False

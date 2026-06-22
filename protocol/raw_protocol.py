import struct
from typing import Optional
from protocol.base_protocol import BaseProtocol
from core.variable import Variable

TYPE_FMT = {
    "uint8":   (1, "B"),
    "int8":    (1, "b"),
    "uint16":  (2, "H"),
    "int16":   (2, "h"),
    "uint32":  (4, "I"),
    "int32":   (4, "i"),
    "float32": (4, "f"),
    "float64": (8, "d"),
}

class RawProtocol(BaseProtocol):
    def __init__(self, comm):
        self.comm = comm

    def read(self, variable: Variable) -> Optional[float]:
        raw = self._request(variable)
        if raw is None:
            return None
        p = variable.params
        start = p.get("start_byte", 0)
        length, fmt = TYPE_FMT.get(variable.data_type, (2, "H"))
        byte_order = ">" if p.get("byte_order", "big") == "big" else "<"
        chunk = raw[start: start + length]
        if len(chunk) < length:
            return None
        return float(struct.unpack(byte_order + fmt, chunk)[0])

    def _request(self, variable: Variable) -> Optional[bytes]:
        p = variable.params
        if variable.comm_type == "CAN":
            target_id = int(p.get("can_id", "0x100"), 16)
            for _ in range(50):
                result = self.comm.recv(timeout=0.05)
                if result and result[0] == target_id:
                    return result[1]
            return None
        else:
            return self.comm.recv(timeout=1.0)

    def write(self, variable: Variable, value: float) -> bool:
        p = variable.params
        length, fmt = TYPE_FMT.get(variable.data_type, (2, "H"))
        byte_order = ">" if p.get("byte_order", "big") == "big" else "<"
        data = bytearray(8)
        start = p.get("start_byte", 0)
        packed = struct.pack(byte_order + fmt, int(value))
        data[start:start + length] = packed
        if variable.comm_type == "CAN":
            can_id = int(p.get("can_id", "0x100"), 16)
            return self.comm.send(can_id, bytes(data))
        return self.comm.send(bytes(data))

import struct
from typing import Optional
from protocol.base_protocol import BaseProtocol
from protocol.raw_protocol import TYPE_FMT
from core.variable import Variable

class UDSProtocol(BaseProtocol):
    """UDS ISO 14229 — ReadDataByIdentifier (SID 0x22)"""

    def __init__(self, comm):
        self.comm = comm

    def read(self, variable: Variable) -> Optional[float]:
        p = variable.params
        did_str = p.get("did", "0xF187")
        did = int(did_str, 16) if isinstance(did_str, str) else did_str
        request = bytes([0x03, 0x22, (did >> 8) & 0xFF, did & 0xFF,
                         0x00, 0x00, 0x00, 0x00])
        if variable.comm_type == "CAN":
            can_id = int(p.get("can_id", "0x7E0"), 16)
            if not self.comm.send(can_id, request):
                return None
            recv_id = int(p.get("can_id_resp", hex(can_id + 8)), 16)
            for _ in range(100000):
                result = self.comm.recv(timeout=0.001)
                if result and result[0] == recv_id:
                    return self._parse_response(result[1], variable)
        else:
            if not self.comm.send(request):
                return None
            resp = self.comm.recv(timeout=1.0)
            if resp:
                return self._parse_response(resp, variable)
        return None

    def _parse_response(self, data: bytes, variable: Variable) -> Optional[float]:
        if len(data) < 4 or data[0] != 0x62:
            return None
        p = variable.params
        offset = p.get("byte_offset", 0)
        length, fmt = TYPE_FMT.get(variable.data_type, (2, "H"))
        payload = data[3:]
        chunk = payload[offset: offset + length]
        if len(chunk) < length:
            return None
        return float(struct.unpack(">" + fmt, chunk)[0])

    def write(self, variable: Variable, value: float) -> bool:
        p = variable.params
        did_str = p.get("did", "0xF187")
        did = int(did_str, 16) if isinstance(did_str, str) else did_str
        length, fmt = TYPE_FMT.get(variable.data_type, (2, "H"))
        packed = struct.pack(">" + fmt, int(value))
        request = bytes([0x04 + length - 1, 0x2E,
                         (did >> 8) & 0xFF, did & 0xFF]) + packed
        request = request.ljust(8, b'\x00')
        if variable.comm_type == "CAN":
            can_id = int(p.get("can_id", "0x7E0"), 16)
            return self.comm.send(can_id, request)
        return self.comm.send(request)

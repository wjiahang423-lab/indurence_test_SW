from typing import Optional
from protocol.base_protocol import BaseProtocol
from core.variable import Variable

class ModbusProtocol(BaseProtocol):
    def __init__(self):
        self._client = None

    def _get_client(self, variable: Variable):
        from pymodbus.client import ModbusTcpClient
        p = variable.params
        ip = p.get("ip", "127.0.0.1")
        port = int(p.get("port", 502))
        if self._client is None:
            self._client = ModbusTcpClient(ip, port=port)
            self._client.connect()
        return self._client

    def read(self, variable: Variable) -> Optional[float]:
        try:
            client = self._get_client(variable)
            p = variable.params
            addr = int(p.get("register_addr", 0))
            count = int(p.get("register_count", 1))
            unit = int(p.get("unit_id", 1))
            result = client.read_holding_registers(addr, count, unit)
            if result.isError():
                return None
            return float(result.registers[0])
        except Exception as e:
            print(f"[Modbus] read failed: {e}")
            self._client = None
            return None

    def write(self, variable: Variable, value: float) -> bool:
        try:
            client = self._get_client(variable)
            p = variable.params
            addr = int(p.get("register_addr", 0))
            unit = int(p.get("unit_id", 1))
            result = client.write_register(addr, int(value), unit)
            return not result.isError()
        except Exception:
            return False

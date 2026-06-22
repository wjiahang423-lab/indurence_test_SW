from typing import Dict
from protocol.base_protocol import BaseProtocol

def create_protocol(protocol_name: str, comm, a2l_dict: Dict = None) -> BaseProtocol:
    if protocol_name == "Raw":
        from protocol.raw_protocol import RawProtocol
        return RawProtocol(comm)
    if protocol_name == "UDS":
        from protocol.uds_protocol import UDSProtocol
        return UDSProtocol(comm)
    if protocol_name == "XCP":
        from protocol.xcp_protocol import XCPProtocol
        return XCPProtocol(comm, a2l_dict or {})
    if protocol_name == "Modbus":
        from protocol.modbus_protocol import ModbusProtocol
        return ModbusProtocol()
    raise ValueError(f"Unknown protocol: {protocol_name}")

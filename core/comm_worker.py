"""
Worker process: 独立进程，负责所有 CAN/以太网通讯和协议读取。
通过 multiprocessing.Queue 向主进程发送数据。
"""
import time
import struct
from typing import Dict, List, Optional
from multiprocessing import Queue

_LENGTH_MAP = {"uint8":1,"int8":1,"uint16":2,"int16":2,
               "uint32":4,"int32":4,"float32":4,"float64":8}
_FMT_MAP    = {"uint8":"B","int8":"b","uint16":"H","int16":"h",
               "uint32":"I","int32":"i","float32":"f","float64":"d"}


# ─── XCP reader（维持连接状态，不重复 CONNECT）──────────────────────────────

def _drain_bus(bus) -> dict:
    """非阻塞地取出总线队列中所有待收消息，返回 {(arb_id, extended): msg} 字典。
    每个 ID 只保留最新一帧（用于 Raw CAN 采样）。"""
    buf = {}
    for _ in range(2000):
        try:
            msg = bus.recv(timeout=0)
        except Exception:
            break
        if msg is None:
            break
        if not msg.is_error_frame:
            buf[(msg.arbitration_id, msg.is_extended_id)] = msg
    return buf


class _XCPReader:
    def __init__(self, bus, send_id: int, recv_id: int, extended: bool = True):
        self.bus = bus
        self.send_id = send_id
        self.recv_id = recv_id
        self.extended = extended
        self._connected = False

    def _send_recv(self, data: list) -> Optional[bytes]:
        import can
        # ① 冲洗队列：把上一次 XCP 交换遗留的响应帧全部丢弃，确保后续 recv 得到的
        #    一定是本次请求的响应，而不是上轮超时后迟到的帧。
        for _ in range(500):
            try:
                stale = self.bus.recv(timeout=0)
            except Exception:
                break
            if stale is None:
                break

        # ② 发送请求
        payload = bytes(data[:8] + [0] * max(0, 8 - len(data)))
        try:
            self.bus.send(can.Message(
                arbitration_id=self.send_id,
                data=payload,
                is_extended_id=self.extended,
                is_fd=False,
            ))
        except Exception:
            return None

        # ③ 等待响应
        deadline = time.time() + 0.3
        while time.time() < deadline:
            msg = self.bus.recv(timeout=0.001)
            if msg and not msg.is_error_frame and msg.arbitration_id == self.recv_id:
                return bytes(msg.data)
        return None

    def connect(self) -> bool:
        if self._connected:
            return True
        resp = self._send_recv([0xFF, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
        self._connected = bool(resp and len(resp) > 0 and resp[0] == 0xFF)
        return self._connected

    def short_upload(self, address: int, length: int) -> Optional[bytes]:
        if not self.connect():
            self._connected = False
            return None
        addr_b = list(struct.pack("<I", address))
        resp = self._send_recv([0xF4, length, 0x00, 0x00] + addr_b)
        if not resp or resp[0] != 0xFF:
            self._connected = False   # 下次重连
            return None
        return bytes(resp[1: 1 + length])


# ─── 协议读取函数 ─────────────────────────────────────────────────────────────

def _read_xcp(var: dict, bus, readers: dict, data_queue=None) -> Optional[float]:
    p = var.get("params", {})
    send_id  = int(p.get("can_id_send", "0x6C6"), 16)
    recv_id  = int(p.get("can_id_recv", "0x6C7"), 16)
    extended = p.get("extended", True)
    key = (send_id, recv_id)
    if key not in readers:
        readers[key] = _XCPReader(bus, send_id, recv_id, extended)

    addr_str = p.get("address", "") or var.get("_a2l_dict", {}).get(p.get("a2l_name", ""), "")
    if not addr_str:
        if data_queue:
            data_queue.put({"type": "error",
                            "msg": f"XCP [{var.get('name')}]: 地址为空"})
        return None

    dt = var.get("data_type", "float32")
    length = _LENGTH_MAP.get(dt, 4)
    fmt    = _FMT_MAP.get(dt, "f")

    raw = readers[key].short_upload(int(addr_str, 16), length)
    if not raw or len(raw) < length:
        if data_queue:
            data_queue.put({"type": "error",
                            "msg": f"XCP [{var.get('name')}]: short_upload 无响应 addr={addr_str}"})
        return None
    return float(struct.unpack("<" + fmt, raw[:length])[0])


def _read_raw(var: dict, raw_buffer: dict) -> Optional[float]:
    """从滚动缓存中读取 Raw CAN 值（不阻塞 bus，避免多变量互相吃消息）。"""
    p          = var.get("params", {})
    target_id  = int(p.get("can_id", "0x100"), 16)
    extended   = p.get("extended", True)
    start      = p.get("start_byte", 0)
    dt         = var.get("data_type", "uint16")
    length     = _LENGTH_MAP.get(dt, 2)
    fmt        = _FMT_MAP.get(dt, "H")
    byte_order = ">" if p.get("byte_order", "big") == "big" else "<"

    msg = raw_buffer.get((target_id, extended))
    if msg is None:
        return None
    chunk = bytes(msg.data)[start: start + length]
    if len(chunk) >= length:
        return float(struct.unpack(byte_order + fmt, chunk)[0])
    return None


def _read_uds(var: dict, bus) -> Optional[float]:
    import can
    p        = var.get("params", {})
    extended = p.get("extended", True)
    did_str  = p.get("did", "0xF187")
    did      = int(did_str, 16) if isinstance(did_str, str) else did_str
    can_id   = int(p.get("can_id",  "0x7E0"), 16)
    recv_id  = int(p.get("can_id_resp", hex(can_id + 8)), 16)
    request  = bytes([0x03, 0x22, (did >> 8) & 0xFF, did & 0xFF, 0, 0, 0, 0])
    # 冲洗队列，避免收到上一次交换的残留响应帧
    _drain_bus(bus)
    try:
        bus.send(can.Message(arbitration_id=can_id, data=request,
                             is_extended_id=extended, is_fd=False))
    except Exception:
        return None
    deadline = time.time() + 0.3
    while time.time() < deadline:
        resp = bus.recv(timeout=0.001)
        if resp and not resp.is_error_frame and resp.arbitration_id == recv_id:
            data = bytes(resp.data)
            if len(data) >= 4 and data[0] == 0x62:
                dt     = var.get("data_type", "uint16")
                length = _LENGTH_MAP.get(dt, 2)
                fmt    = _FMT_MAP.get(dt, "H")
                offset = p.get("byte_offset", 0)
                chunk  = data[3:][offset: offset + length]
                if len(chunk) >= length:
                    return float(struct.unpack(">" + fmt, chunk)[0])
    return None


def _read_modbus(var: dict, clients: dict) -> Optional[float]:
    p    = var.get("params", {})
    ip   = p.get("ip",   "127.0.0.1")
    port = int(p.get("port", 502))
    key  = (ip, port)
    if key not in clients:
        from pymodbus.client import ModbusTcpClient
        c = ModbusTcpClient(ip, port=port)
        c.connect()
        clients[key] = c
    client = clients[key]
    try:
        result = client.read_holding_registers(
            int(p.get("register_addr", 0)),
            int(p.get("register_count", 1)),
            int(p.get("unit_id", 1))
        )
        if result.isError():
            return None
        return float(result.registers[0])
    except Exception:
        clients.pop(key, None)
        return None


# ─── Worker 进程入口 ──────────────────────────────────────────────────────────

def worker_main(can_config: dict, variables_data: list,
                interval: float, duration: int,
                data_queue: Queue, cmd_queue: Queue):
    """Worker 进程入口（全部 I/O 在此进程中完成）"""
    import can as can_lib

    # 创建 CAN Bus
    bus = None
    if can_config.get("enabled"):
        try:
            if can_config.get("fd"):
                bus = can_lib.Bus(
                    interface=can_config["interface"],
                    channel=can_config["channel"],
                    fd=True,
                    **can_config.get("fd_params", {})
                )
            else:
                bus = can_lib.Bus(
                    interface=can_config["interface"],
                    channel=can_config["channel"],
                    bitrate=can_config["bitrate"],
                    fd=False,
                )
        except Exception as e:
            data_queue.put({"type": "error", "msg": f"CAN init failed: {e}"})

    xcp_readers: dict = {}
    modbus_clients: dict = {}

    start_time  = time.time()
    last_sample = 0.0
    last_prog   = 0.0
    paused      = False

    while True:
        # 处理控制命令
        try:
            while True:
                cmd = cmd_queue.get_nowait()
                if cmd == "stop":
                    _shutdown(bus, modbus_clients)
                    return
                elif cmd == "pause":
                    paused = True
                elif cmd == "resume":
                    paused = False
        except Exception:
            pass

        now     = time.time()
        elapsed = int(now - start_time)

        # 每秒发一次进度
        if now - last_prog >= 1.0:
            remaining = max(0, duration - elapsed) if duration > 0 else 0
            data_queue.put({"type": "progress",
                            "elapsed": elapsed, "remaining": remaining})
            last_prog = now

        # 到时结束
        if duration > 0 and elapsed >= duration:
            data_queue.put({"type": "progress",
                            "elapsed": duration, "remaining": 0})
            data_queue.put({"type": "finished"})
            break

        if paused:
            time.sleep(0.05)
            continue

        # 按采样间隔采集
        if now - last_sample >= interval:
            last_sample = now
            results = {}

            # ── 采样前一次性收集所有待收的 Raw CAN 帧 ──────────────────────────
            # 必须在任何 XCP/UDS 请求发出之前完成，否则 _XCPReader._send_recv
            # 内部的冲洗步骤会把这些 Raw 帧一并丢弃。
            raw_buffer: dict = {}
            if bus:
                raw_buffer = _drain_bus(bus)

            for var in variables_data:
                if not var.get("enabled", True):
                    continue
                proto      = var.get("protocol",  "Raw")
                comm_type  = var.get("comm_type", "CAN")
                try:
                    val = None
                    if comm_type == "CAN" and bus:
                        if   proto == "XCP":  val = _read_xcp(var, bus, xcp_readers, data_queue)
                        elif proto == "Raw":  val = _read_raw(var, raw_buffer)
                        elif proto == "UDS":  val = _read_uds(var, bus)
                    elif proto == "Modbus":
                        val = _read_modbus(var, modbus_clients)

                    if val is not None:
                        results[var["id"]] = val
                        tl = var.get("threshold_low")
                        th = var.get("threshold_high")
                        if tl is not None and val < tl:
                            data_queue.put({"type": "alarm", "var_id": var["id"],
                                            "value": val, "alarm_type": "low"})
                        elif th is not None and val > th:
                            data_queue.put({"type": "alarm", "var_id": var["id"],
                                            "value": val, "alarm_type": "high"})
                except Exception as e:
                    data_queue.put({"type": "error",
                                    "msg": f"Read {var.get('name','?')} failed: {e}"})

            if results:
                data_queue.put({"type": "data", "values": results})

        time.sleep(0.02)

    _shutdown(bus, modbus_clients)


def _shutdown(bus, modbus_clients: dict):
    for c in modbus_clients.values():
        try: c.close()
        except: pass
    if bus:
        try: bus.shutdown()
        except: pass

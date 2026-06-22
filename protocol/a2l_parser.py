import re
from typing import Dict

def parse_a2l(file_path: str) -> Dict[str, str]:
    """解析 A2L 文件，返回 {变量名: 十六进制地址} 字典"""
    result = {}
    with open(file_path, encoding="utf-8", errors="replace") as f:
        content = f.read()

    # MEASUREMENT: ECU_ADDRESS
    m_pat = re.compile(
        r'/begin\s+MEASUREMENT\s+(\w+)\s+"[^"]*"[^/]*?ECU_ADDRESS\s+(0x[0-9a-fA-F]+)',
        re.DOTALL
    )
    for name, addr in m_pat.findall(content):
        result[name] = addr

    # CHARACTERISTIC: VALUE address（VALUE 紧跟 description）
    c_pat = re.compile(
        r'/begin\s+CHARACTERISTIC\s+(\w+)\s+"[^"]*"\s+VALUE\s+(0x[0-9a-fA-F]+)',
        re.DOTALL
    )
    for name, addr in c_pat.findall(content):
        result[name] = addr

    return result

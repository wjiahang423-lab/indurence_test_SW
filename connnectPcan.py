import can
# 列出所有 PCAN 可用通道
from can.interfaces.pcan import PcanBus
print(PcanBus.get_available_interfaces())
import uuid
import json
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any

PROTOCOLS = ["Raw", "UDS", "XCP", "Modbus"]
COMM_TYPES = ["CAN", "Ethernet"]
DATA_TYPES = ["uint8", "int8", "uint16", "int16", "uint32", "int32", "float32", "float64"]

@dataclass
class Variable:
    name: str
    comm_type: str
    protocol: str
    params: Dict[str, Any]
    data_type: str = "float32"
    unit: str = ""
    threshold_low: Optional[float] = None
    threshold_high: Optional[float] = None
    enabled: bool = True
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, s: str) -> "Variable":
        return cls(**json.loads(s))

    def check_threshold(self, value: float) -> Optional[str]:
        if self.threshold_low is not None and value < self.threshold_low:
            return "low"
        if self.threshold_high is not None and value > self.threshold_high:
            return "high"
        return None

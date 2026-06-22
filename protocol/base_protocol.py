from abc import ABC, abstractmethod
from typing import Optional
from core.variable import Variable

class BaseProtocol(ABC):
    @abstractmethod
    def read(self, variable: Variable) -> Optional[float]: ...

    @abstractmethod
    def write(self, variable: Variable, value: float) -> bool: ...

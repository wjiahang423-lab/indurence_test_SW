from abc import ABC, abstractmethod
from typing import Optional

class BaseComm(ABC):
    @abstractmethod
    def connect(self) -> bool: ...

    @abstractmethod
    def disconnect(self): ...

    @abstractmethod
    def send(self, data: bytes) -> bool: ...

    @abstractmethod
    def recv(self, timeout: float = 1.0) -> Optional[bytes]: ...

    @property
    @abstractmethod
    def is_connected(self) -> bool: ...

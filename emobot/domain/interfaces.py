from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class LoggerInterface(ABC):
    @abstractmethod
    def debug(self, message: str, **kwargs): pass
    @abstractmethod
    def info(self, message: str, **kwargs): pass
    @abstractmethod
    def warning(self, message: str, **kwargs): pass
    @abstractmethod
    def error(self, message: str, **kwargs): pass
    @abstractmethod
    def critical(self, message: str, **kwargs): pass

class ConfigInterface(ABC):
    @abstractmethod
    def get(self, key: str, default: Any = None) -> Any: pass
    @abstractmethod
    def validate(self) -> bool: pass

class DatabaseInterface(ABC):
    @abstractmethod
    async def connect(self) -> bool: pass
    @abstractmethod
    async def disconnect(self) -> None: pass
    @abstractmethod
    async def execute(self, query: str, params: tuple = None) -> Any: pass
    @abstractmethod
    async def fetch_one(self, query: str, params: tuple = None) -> Optional[Dict[str, Any]]: pass

class MemoryManagerInterface(ABC):
    @abstractmethod
    def cleanup(self) -> None: pass
    @abstractmethod
    def get_usage_stats(self) -> Dict[str, Any]: pass

class LLMProviderInterface(ABC):
    @abstractmethod
    async def generate_response(self, system_prompt: str, user_input: str, state: Dict[str, float]) -> str: pass

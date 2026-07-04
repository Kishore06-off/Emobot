"""
Dependency Injection Container for Emobot
Provides centralized dependency management and reduces coupling
"""

from typing import Dict, Any, Type, TypeVar, Callable, Optional
from abc import ABC, abstractmethod

T = TypeVar('T')

class DIContainer:
    """Simple dependency injection container"""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._factories: Dict[str, Callable] = {}
        self._singletons: Dict[str, Any] = {}
    
    def register_singleton(self, interface: Type[T], implementation: Type[T]) -> None:
        """Register a singleton service"""
        key = interface.__name__
        self._services[key] = implementation
    
    def register_factory(self, interface: Type[T], factory: Callable[[], T]) -> None:
        """Register a factory function for a service"""
        key = interface.__name__
        self._factories[key] = factory
    
    def register_instance(self, interface: Type[T], instance: T) -> None:
        """Register a specific instance"""
        key = interface.__name__
        self._singletons[key] = instance
    
    def get(self, interface: Type[T]) -> T:
        """Get a service instance"""
        key = interface.__name__
        
        # Check for pre-registered instance
        if key in self._singletons:
            return self._singletons[key]
        
        # Check for factory
        if key in self._factories:
            instance = self._factories[key]()
            self._singletons[key] = instance
            return instance
        
        # Check for service class
        if key in self._services:
            service_class = self._services[key]
            instance = service_class()
            self._singletons[key] = instance
            return instance
        
        raise ValueError(f"Service {key} not registered")
    
    def has(self, interface: Type[T]) -> bool:
        """Check if a service is registered"""
        key = interface.__name__
        return key in self._services or key in self._factories or key in self._singletons

# Global container instance
container = DIContainer()

# Service interfaces for dependency injection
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
    def connect(self) -> bool: pass
    
    @abstractmethod
    def disconnect(self) -> None: pass
    
    @abstractmethod
    def execute(self, query: str, params: tuple = None) -> Any: pass

class MemoryManagerInterface(ABC):
    @abstractmethod
    def cleanup(self) -> None: pass
    
    @abstractmethod
    def get_usage_stats(self) -> Dict[str, Any]: pass

# Decorator for dependency injection
def inject(interface: Type[T]):
    """Decorator for injecting dependencies"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if interface.__name__ not in kwargs:
                kwargs[interface.__name__.lower()] = container.get(interface)
            return func(*args, **kwargs)
        return wrapper
    return decorator

def inject_async(interface: Type[T]):
    """Decorator for injecting dependencies in async functions"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            if interface.__name__ not in kwargs:
                kwargs[interface.__name__.lower()] = container.get(interface)
            return await func(*args, **kwargs)
        return wrapper
    return decorator

# Service locator for easier access
class ServiceLocator:
    """Service locator for accessing dependencies"""
    
    @staticmethod
    def get_logger() -> LoggerInterface:
        return container.get(LoggerInterface)
    
    @staticmethod
    def get_config() -> ConfigInterface:
        return container.get(ConfigInterface)
    
    @staticmethod
    def get_database() -> DatabaseInterface:
        return container.get(DatabaseInterface)
    
    @staticmethod
    def get_memory_manager() -> MemoryManagerInterface:
        return container.get(MemoryManagerInterface)

    @staticmethod
    def get_security_validator():
        from emobot.security_enhancements import EnhancedSecurityValidator
        return container.get(EnhancedSecurityValidator)

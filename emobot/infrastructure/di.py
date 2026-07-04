from typing import Dict, Any, Type, TypeVar, Callable

T = TypeVar('T')

class DIContainer:
    """Enterprise IoC / Dependency Injection container"""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._factories: Dict[str, Callable] = {}
        self._singletons: Dict[str, Any] = {}
    
    def register_singleton(self, interface: Type[T], implementation: Type[T]) -> None:
        self._services[interface.__name__] = implementation
    
    def register_factory(self, interface: Type[T], factory: Callable[[], T]) -> None:
        self._factories[interface.__name__] = factory
    
    def register_instance(self, interface: Type[T], instance: T) -> None:
        self._singletons[interface.__name__] = instance
    
    def get(self, interface: Type[T]) -> T:
        key = interface.__name__
        if key in self._singletons:
            return self._singletons[key]
        if key in self._factories:
            instance = self._factories[key]()
            self._singletons[key] = instance
            return instance
        if key in self._services:
            instance = self._services[key]()
            self._singletons[key] = instance
            return instance
        raise ValueError(f"Service {key} not registered in DI container")

# Global instances initialized at boot
container = DIContainer()

class ServiceLocator:
    """Central access point for registered services across the app"""
    
    @staticmethod
    def get_logger():
        from emobot.domain.interfaces import LoggerInterface
        return container.get(LoggerInterface)
        
    @staticmethod
    def get_db():
        from emobot.domain.interfaces import DatabaseInterface
        return container.get(DatabaseInterface)

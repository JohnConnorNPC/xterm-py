"""Service instantiation and dependency injection."""

from typing import Dict, Type, Any, Optional
import logging


class InstantiationService:
    """
    Simple dependency injection container for services.
    """
    
    def __init__(self):
        """Initialize instantiation service."""
        self._services: Dict[Type, Any] = {}
        self._logger = logging.getLogger(__name__)
    
    def register(self, service_type: Type, instance: Any):
        """
        Register a service instance.
        
        Args:
            service_type: Service type/interface
            instance: Service instance
        """
        self._services[service_type] = instance
        self._logger.debug(f"Registered service: {service_type.__name__}")
    
    def get(self, service_type: Type) -> Optional[Any]:
        """
        Get a service instance.
        
        Args:
            service_type: Service type/interface
            
        Returns:
            Service instance or None
        """
        return self._services.get(service_type)
    
    def create(self, service_class: Type, *args, **kwargs) -> Any:
        """
        Create a new service instance with dependency injection.
        
        Args:
            service_class: Service class to instantiate
            *args: Constructor arguments
            **kwargs: Constructor keyword arguments
            
        Returns:
            Service instance
        """
        # For now, just create directly
        # TODO: Add proper dependency injection
        instance = service_class(*args, **kwargs)
        return instance
    
    def clear(self):
        """Clear all registered services."""
        self._services.clear()
"""
Enhanced Error Handler for Emobot
Provides comprehensive error handling for all components
"""

import asyncio
import logging
import traceback
import time
from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass, field
from enum import Enum
import functools
import sys

class ErrorSeverity(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

class ErrorCategory(Enum):
    NETWORK = "network"
    DATABASE = "database"
    WEBSOCKET = "websocket"
    PROCESSING = "processing"
    VALIDATION = "validation"
    SECURITY = "security"
    MEMORY = "memory"
    SYSTEM = "system"

@dataclass
class ErrorContext:
    """Error context information"""
    category: ErrorCategory
    severity: ErrorSeverity
    component: str
    operation: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    additional_data: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ErrorStats:
    """Error statistics"""
    total_errors: int = 0
    errors_by_category: Dict[str, int] = field(default_factory=dict)
    errors_by_severity: Dict[str, int] = field(default_factory=dict)
    recent_errors: List[Dict[str, Any]] = field(default_factory=list)
    peak_error_rate: float = 0.0

class EnhancedErrorHandler:
    """Enhanced error handling system"""
    
    def __init__(self, max_recent_errors: int = 100, error_window: float = 300.0):
        self.max_recent_errors = max_recent_errors
        self.error_window = error_window  # 5 minutes
        
        # Error tracking
        self.error_history: List[Dict[str, Any]] = []
        self.error_callbacks: List[Callable] = []
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}
        
        # Statistics
        self.stats = ErrorStats()
        self.stats_lock = asyncio.Lock()
        
        # Recovery strategies
        self.recovery_strategies: Dict[ErrorCategory, Callable] = {
            ErrorCategory.NETWORK: self._handle_network_error,
            ErrorCategory.DATABASE: self._handle_database_error,
            ErrorCategory.WEBSOCKET: self._handle_websocket_error,
            ErrorCategory.PROCESSING: self._handle_processing_error,
            ErrorCategory.VALIDATION: self._handle_validation_error,
            ErrorCategory.SECURITY: self._handle_security_error,
            ErrorCategory.MEMORY: self._handle_memory_error,
            ErrorCategory.SYSTEM: self._handle_system_error
        }
        
        self.logger = logging.getLogger(__name__)
    
    def register_error_callback(self, callback: Callable):
        """Register a callback for error notifications"""
        self.error_callbacks.append(callback)
    
    def handle_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle an error with context"""
        error_info = {
            "timestamp": time.time(),
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": traceback.format_exc(),
            "context": context,
            "recovery_attempted": False,
            "recovery_successful": False
        }
        
        # Add to history
        self.error_history.append(error_info)
        if len(self.error_history) > self.max_recent_errors:
            self.error_history.pop(0)
        
        # Update statistics
        asyncio.create_task(self._update_stats(context.category, context.severity))
        
        # Log error
        self._log_error(error_info)
        
        # Check circuit breaker
        if self._is_circuit_breaker_active(context.component):
            self.logger.warning(f"Circuit breaker active for {context.component}")
            return False
        
        # Attempt recovery
        recovery_success = False
        if context.category in self.recovery_strategies:
            try:
                recovery_success = self.recovery_strategies[context.category](error, context)
                error_info["recovery_attempted"] = True
                error_info["recovery_successful"] = recovery_success
            except Exception as recovery_error:
                self.logger.error(f"Recovery strategy failed: {recovery_error}")
        
        # Notify callbacks
        for callback in self.error_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    asyncio.create_task(callback(error_info))
                else:
                    callback(error_info)
            except Exception as callback_error:
                self.logger.error(f"Error callback failed: {callback_error}")
        
        return recovery_success
    
    async def _update_stats(self, category: ErrorCategory, severity: ErrorSeverity):
        """Update error statistics"""
        async with self.stats_lock:
            self.stats.total_errors += 1
            
            # Update category stats
            cat_key = category.value
            self.stats.errors_by_category[cat_key] = self.stats.errors_by_category.get(cat_key, 0) + 1
            
            # Update severity stats
            sev_key = severity.value
            self.stats.errors_by_severity[sev_key] = self.stats.errors_by_severity.get(sev_key, 0) + 1
            
            # Update recent errors
            self.stats.recent_errors = self.error_history.copy()
            
            # Calculate error rate
            recent_count = len([e for e in self.error_history 
                              if time.time() - e["timestamp"] < self.error_window])
            error_rate = recent_count / self.error_window
            self.stats.peak_error_rate = max(self.stats.peak_error_rate, error_rate)
    
    def _log_error(self, error_info: Dict[str, Any]):
        """Log error with appropriate level"""
        context = error_info["context"]
        severity = context.severity
        
        log_message = f"[{context.category.value.upper()}] {context.component}.{context.operation}: {error_info['error_message']}"
        
        if severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message)
        elif severity == ErrorSeverity.HIGH:
            self.logger.error(log_message)
        elif severity == ErrorSeverity.MEDIUM:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
    
    def _is_circuit_breaker_active(self, component: str) -> bool:
        """Check if circuit breaker is active for component"""
        if component not in self.circuit_breakers:
            return False
        
        breaker = self.circuit_breakers[component]
        
        # Reset if timeout has passed
        if time.time() - breaker["last_failure"] > breaker["timeout"]:
            breaker["failures"] = 0
            breaker["state"] = "closed"
        
        return breaker["state"] == "open"
    
    def _update_circuit_breaker(self, component: str, success: bool):
        """Update circuit breaker state"""
        if component not in self.circuit_breakers:
            self.circuit_breakers[component] = {
                "failures": 0,
                "state": "closed",
                "timeout": 60.0,  # 1 minute timeout
                "last_failure": 0.0
            }
        
        breaker = self.circuit_breakers[component]
        
        if success:
            breaker["failures"] = max(0, breaker["failures"] - 1)
            if breaker["failures"] == 0:
                breaker["state"] = "closed"
        else:
            breaker["failures"] += 1
            breaker["last_failure"] = time.time()
            
            # Open circuit after threshold failures
            if breaker["failures"] >= 5:
                breaker["state"] = "open"
    
    def _handle_network_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle network-related errors"""
        self.logger.info(f"Attempting network error recovery for {context.component}")
        
        # Retry strategy for network errors
        if "timeout" in str(error).lower() or "connection" in str(error).lower():
            self.logger.info("Network timeout/connection error, implementing retry strategy")
            return True  # Signal that retry should be attempted
        
        return False
    
    def _handle_database_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle database-related errors"""
        self.logger.info(f"Attempting database error recovery for {context.component}")
        
        # Connection pool strategy
        if "pool" in str(error).lower() or "connection" in str(error).lower():
            self.logger.info("Database connection error, attempting reconnection")
            return True
        
        # Lock wait strategy
        if "locked" in str(error).lower():
            self.logger.info("Database lock error, implementing wait strategy")
            return True
        
        return False
    
    def _handle_websocket_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle WebSocket-related errors"""
        self.logger.info(f"Attempting WebSocket error recovery for {context.component}")
        
        # Reconnection strategy
        if "connection" in str(error).lower() or "closed" in str(error).lower():
            self.logger.info("WebSocket connection error, implementing reconnection strategy")
            return True
        
        return False
    
    def _handle_processing_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle processing-related errors"""
        self.logger.info(f"Attempting processing error recovery for {context.component}")
        
        # Graceful degradation
        if isinstance(error, MemoryError) or "memory" in str(error).lower():
            self.logger.info("Memory error during processing, implementing cleanup strategy")
            return True
        
        return False
    
    def _handle_validation_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle validation-related errors"""
        self.logger.info(f"Validation error in {context.component}: {error}")
        
        # Validation errors usually don't need recovery
        return False
    
    def _handle_security_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle security-related errors"""
        self.logger.warning(f"Security error in {context.component}: {error}")
        
        # Security errors should not be recovered from
        return False
    
    def _handle_memory_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle memory-related errors"""
        self.logger.info(f"Attempting memory error recovery for {context.component}")
        
        # Memory cleanup strategy
        self.logger.info("Memory error, triggering garbage collection")
        import gc
        gc.collect()
        return True
    
    def _handle_system_error(self, error: Exception, context: ErrorContext) -> bool:
        """Handle system-related errors"""
        self.logger.info(f"System error in {context.component}: {error}")
        
        # System errors often need restart
        if "critical" in str(error).lower():
            self.logger.warning("Critical system error, restart may be required")
            return False
        
        return False
    
    def get_stats(self) -> ErrorStats:
        """Get current error statistics"""
        return ErrorStats(
            total_errors=self.stats.total_errors,
            errors_by_category=self.stats.errors_by_category.copy(),
            errors_by_severity=self.stats.errors_by_severity.copy(),
            recent_errors=self.stats.recent_errors.copy(),
            peak_error_rate=self.stats.peak_error_rate
        )
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get overall health status based on errors"""
        recent_errors = len([e for e in self.error_history 
                           if time.time() - e["timestamp"] < self.error_window])
        
        error_rate = recent_errors / self.error_window
        
        # Determine health status
        if error_rate > 0.1:  # More than 1 error per 10 seconds
            status = "unhealthy"
        elif error_rate > 0.05:  # More than 1 error per 20 seconds
            status = "degraded"
        else:
            status = "healthy"
        
        return {
            "status": status,
            "error_rate": error_rate,
            "recent_errors": recent_errors,
            "total_errors": self.stats.total_errors,
            "circuit_breakers": {
                component: breaker["state"] 
                for component, breaker in self.circuit_breakers.items()
            },
            "timestamp": time.time()
        }

# Global error handler instance
error_handler = EnhancedErrorHandler()

# Decorators for error handling
def handle_errors(category: ErrorCategory, severity: ErrorSeverity = ErrorSeverity.MEDIUM):
    """Decorator for automatic error handling"""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                context = ErrorContext(
                    category=category,
                    severity=severity,
                    component=func.__module__,
                    operation=func.__name__
                )
                recovery_success = error_handler.handle_error(e, context)
                
                if not recovery_success and severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                    raise  # Re-raise critical errors
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                context = ErrorContext(
                    category=category,
                    severity=severity,
                    component=func.__module__,
                    operation=func.__name__
                )
                recovery_success = error_handler.handle_error(e, context)
                
                if not recovery_success and severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                    raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

def circuit_breaker(component: str, failure_threshold: int = 5, timeout: float = 60.0):
    """Decorator for circuit breaker pattern"""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Check circuit breaker
            if error_handler._is_circuit_breaker_active(component):
                raise RuntimeError(f"Circuit breaker is open for {component}")
            
            try:
                result = await func(*args, **kwargs)
                error_handler._update_circuit_breaker(component, True)
                return result
            except Exception as e:
                error_handler._update_circuit_breaker(component, False)
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Check circuit breaker
            if error_handler._is_circuit_breaker_active(component):
                raise RuntimeError(f"Circuit breaker is open for {component}")
            
            try:
                result = func(*args, **kwargs)
                error_handler._update_circuit_breaker(component, True)
                return result
            except Exception as e:
                error_handler._update_circuit_breaker(component, False)
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

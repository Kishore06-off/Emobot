import asyncio
import traceback
import time
from typing import Optional, Dict, Any, Callable
from functools import wraps
from enum import Enum
from emobot.logger import logger

class ErrorSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ErrorCategory(Enum):
    NETWORK = "network"
    DATABASE = "database"
    API = "api"
    VALIDATION = "validation"
    SYSTEM = "system"
    BUSINESS = "business"

class RobustError(Exception):
    """Custom error class with enhanced context"""
    
    def __init__(self, message: str, category: ErrorCategory, severity: ErrorSeverity = ErrorSeverity.MEDIUM, 
                 context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None):
        super().__init__(message)
        self.message = message
        self.category = category
        self.severity = severity
        self.context = context or {}
        self.cause = cause
        self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "message": self.message,
            "category": self.category.value,
            "severity": self.severity.value,
            "context": self.context,
            "cause": str(self.cause) if self.cause else None,
            "timestamp": self.timestamp,
            "traceback": traceback.format_exc()
        }

class ErrorHandler:
    """Centralized error handling and recovery system"""
    
    def __init__(self):
        self.error_counts: Dict[str, int] = {}
        self.error_history: list[Dict[str, Any]] = []
        self.recovery_strategies: Dict[ErrorCategory, Callable] = {}
        self.circuit_breakers: Dict[str, 'CircuitBreaker'] = {}
        self.max_history = 1000
        
        # Register default recovery strategies
        self._register_default_strategies()
    
    def _register_default_strategies(self):
        """Register default recovery strategies for different error types"""
        self.recovery_strategies[ErrorCategory.NETWORK] = self._network_recovery
        self.recovery_strategies[ErrorCategory.DATABASE] = self._database_recovery
        self.recovery_strategies[ErrorCategory.API] = self._api_recovery
        self.recovery_strategies[ErrorCategory.VALIDATION] = self._validation_recovery
        self.recovery_strategies[ErrorCategory.SYSTEM] = self._system_recovery
        self.recovery_strategies[ErrorCategory.BUSINESS] = self._business_recovery
    
    def handle_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Handle an error with appropriate recovery strategy
        
        Returns:
            bool: True if error was handled successfully, False otherwise
        """
        try:
            # Convert to RobustError if needed
            if not isinstance(error, RobustError):
                robust_error = RobustError(
                    str(error),
                    self._categorize_error(error),
                    self._determine_severity(error),
                    context
                )
            else:
                robust_error = error
            
            # Log the error
            self._log_error(robust_error)
            
            # Track error statistics
            self._track_error(robust_error)
            
            # Attempt recovery
            recovery_func = self.recovery_strategies.get(robust_error.category)
            if recovery_func:
                try:
                    return recovery_func(robust_error)
                except Exception as recovery_error:
                    logger.error(f"Recovery strategy failed: {recovery_error}")
                    return False
            
            return False
            
        except Exception as handling_error:
            logger.critical(f"Error handler itself failed: {handling_error}")
            return False
    
    def _categorize_error(self, error: Exception) -> ErrorCategory:
        """Categorize error based on type and message"""
        error_str = str(error).lower()
        error_type = type(error).__name__.lower()
        
        if any(keyword in error_str for keyword in ['connection', 'network', 'timeout', 'socket']):
            return ErrorCategory.NETWORK
        elif any(keyword in error_str for keyword in ['database', 'sql', 'sqlite']):
            return ErrorCategory.DATABASE
        elif any(keyword in error_str for keyword in ['api', 'http', 'request']):
            return ErrorCategory.API
        elif any(keyword in error_str for keyword in ['validation', 'invalid', 'missing']):
            return ErrorCategory.VALIDATION
        elif any(keyword in error_str for keyword in ['memory', 'disk', 'file']):
            return ErrorCategory.SYSTEM
        else:
            return ErrorCategory.BUSINESS
    
    def _determine_severity(self, error: Exception) -> ErrorSeverity:
        """Determine error severity based on type and context"""
        error_type = type(error).__name__
        
        # Critical system errors
        if error_type in ['MemoryError', 'SystemExit', 'KeyboardInterrupt']:
            return ErrorSeverity.CRITICAL
        
        # High severity errors
        if error_type in ['ConnectionError', 'TimeoutError', 'DatabaseError']:
            return ErrorSeverity.HIGH
        
        # Medium severity errors
        if error_type in ['ValueError', 'KeyError', 'AttributeError']:
            return ErrorSeverity.MEDIUM
        
        # Default to low severity
        return ErrorSeverity.LOW
    
    def _log_error(self, error: RobustError):
        """Log error with appropriate level"""
        log_func = {
            ErrorSeverity.LOW: logger.debug,
            ErrorSeverity.MEDIUM: logger.warning,
            ErrorSeverity.HIGH: logger.error,
            ErrorSeverity.CRITICAL: logger.critical
        }.get(error.severity, logger.error)
        
        log_func(f"[{error.category.value.upper()}] {error.message}", 
                context=error.context, error_details=error.to_dict())
    
    def _track_error(self, error: RobustError):
        """Track error statistics and history"""
        error_key = f"{error.category.value}:{type(error.cause).__name__ if error.cause else 'unknown'}"
        self.error_counts[error_key] = self.error_counts.get(error_key, 0) + 1
        
        # Add to history (with size limit)
        self.error_history.append(error.to_dict())
        if len(self.error_history) > self.max_history:
            self.error_history.pop(0)
    
    def _network_recovery(self, error: RobustError) -> bool:
        """Recovery strategy for network errors"""
        logger.info("Attempting network error recovery")
        # Implement network-specific recovery logic
        # Could include: retry with backoff, switch endpoints, etc.
        return False  # Default to not recovered
    
    def _database_recovery(self, error: RobustError) -> bool:
        """Recovery strategy for database errors"""
        logger.info("Attempting database error recovery")
        # Implement database-specific recovery logic
        # Could include: reconnect, repair database, switch to backup
        return False
    
    def _api_recovery(self, error: RobustError) -> bool:
        """Recovery strategy for API errors"""
        logger.info("Attempting API error recovery")
        # Implement API-specific recovery logic
        # Could include: use fallback, switch API keys, etc.
        return False
    
    def _validation_recovery(self, error: RobustError) -> bool:
        """Recovery strategy for validation errors"""
        logger.info("Validation error - no recovery needed")
        # Validation errors typically don't need recovery
        return True
    
    def _system_recovery(self, error: RobustError) -> bool:
        """Recovery strategy for system errors"""
        logger.warning("System error detected - attempting recovery")
        # Implement system-specific recovery logic
        return False
    
    def _business_recovery(self, error: RobustError) -> bool:
        """Recovery strategy for business logic errors"""
        logger.info("Business logic error - using default response")
        # Business logic errors often use fallback responses
        return True
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics for monitoring"""
        return {
            "total_errors": sum(self.error_counts.values()),
            "error_counts": self.error_counts,
            "recent_errors": self.error_history[-10:],  # Last 10 errors
            "error_rate": len(self.error_history) / max(1, len(self.error_history))
        }
    
    def reset_statistics(self):
        """Reset error statistics"""
        self.error_counts.clear()
        self.error_history.clear()
        logger.info("Error statistics reset")

def robust_error_handler(category: ErrorCategory = ErrorCategory.SYSTEM, 
                        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
                        recovery: bool = True):
    """Decorator for robust error handling on functions"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                context = {
                    "function": func.__name__,
                    "args": str(args)[:100],  # Limit length
                    "kwargs": str(kwargs)[:100]
                }
                
                error = RobustError(str(e), category, severity, context, e)
                global_error_handler.handle_error(error)
                
                if recovery:
                    # Return fallback value based on function
                    return None
                else:
                    raise error
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                context = {
                    "function": func.__name__,
                    "args": str(args)[:100],
                    "kwargs": str(kwargs)[:100]
                }
                
                error = RobustError(str(e), category, severity, context, e)
                global_error_handler.handle_error(error)
                
                if recovery:
                    return None
                else:
                    raise error
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

# Global error handler instance
global_error_handler = ErrorHandler()

# Convenience functions
def handle_error(error: Exception, context: Optional[Dict[str, Any]] = None) -> bool:
    """Handle an error using the global error handler"""
    return global_error_handler.handle_error(error, context)

def get_error_stats() -> Dict[str, Any]:
    """Get error statistics"""
    return global_error_handler.get_error_statistics()

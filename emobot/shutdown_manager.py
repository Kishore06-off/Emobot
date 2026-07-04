import asyncio
import signal
import time
import os
from typing import List, Callable, Optional
from emobot.logger import logger
from session_manager import session_manager
from circuit_breaker import circuit_breaker_registry

class ShutdownManager:
    """Manages graceful shutdown procedures"""
    
    def __init__(self):
        self.shutdown_handlers: List[Callable] = []
        self.is_shutting_down = False
        self.shutdown_timeout = 30.0  # Maximum time to wait for shutdown
        self._shutdown_event = asyncio.Event()
        
    def register_shutdown_handler(self, handler: Callable, priority: int = 0):
        """Register a shutdown handler with optional priority"""
        handler_info = {"handler": handler, "priority": priority}
        self.shutdown_handlers.append(handler_info)
        # Sort by priority (higher priority first)
        self.shutdown_handlers.sort(key=lambda x: x["priority"], reverse=True)
        logger.debug(f"Registered shutdown handler with priority {priority}")
    
    async def graceful_shutdown(self, signal_name: str = "SIGTERM"):
        """Execute graceful shutdown procedures"""
        if self.is_shutting_down:
            logger.warning("Shutdown already in progress")
            return
        
        self.is_shutting_down = True
        logger.critical(f"Starting graceful shutdown ({signal_name})")
        start_time = time.time()
        
        try:
            # Execute shutdown handlers in priority order
            for handler_info in self.shutdown_handlers:
                handler = handler_info["handler"]
                priority = handler_info["priority"]
                
                try:
                    logger.info(f"Executing shutdown handler (priority {priority})")
                    
                    # Run handler with timeout
                    if asyncio.iscoroutinefunction(handler):
                        await asyncio.wait_for(handler(), timeout=5.0)
                    else:
                        handler()
                    
                    logger.debug(f"Shutdown handler completed (priority {priority})")
                    
                except asyncio.TimeoutError:
                    logger.error(f"Shutdown handler timed out (priority {priority})")
                except Exception as e:
                    logger.error(f"Shutdown handler failed (priority {priority}): {e}")
            
            shutdown_duration = time.time() - start_time
            logger.critical(f"Graceful shutdown completed in {shutdown_duration:.2f} seconds")
            
        except Exception as e:
            logger.critical(f"Error during graceful shutdown: {e}")
        finally:
            self._shutdown_event.set()
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            signal_name = signal.Signals(signum).name
            logger.info(f"Received signal {signal_name}")
            asyncio.create_task(self.graceful_shutdown(signal_name))
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
        
        # On Windows, SIGBREAK is available
        if hasattr(signal, 'SIGBREAK'):
            signal.signal(signal.SIGBREAK, signal_handler)
        
        logger.info("Signal handlers registered for graceful shutdown")
    
    async def wait_for_shutdown(self):
        """Wait for shutdown to complete"""
        await self._shutdown_event.wait()

# Global shutdown manager
shutdown_manager = ShutdownManager()

# Register default shutdown handlers
def register_default_handlers():
    """Register default shutdown handlers"""
    
    async def cleanup_sessions():
        """Clean up all active sessions"""
        logger.info("Cleaning up active sessions...")
        try:
            active_count = session_manager.get_active_session_count()
            if active_count > 0:
                logger.info(f"Closing {active_count} active sessions")
                
                # Close all sessions
                session_ids = list(session_manager.sessions.keys())
                for session_id in session_ids:
                    await session_manager.remove_session(session_id)
                
                logger.info("All sessions cleaned up")
            else:
                logger.info("No active sessions to clean up")
                
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {e}")
    
    def cleanup_circuit_breakers():
        """Reset all circuit breakers"""
        logger.info("Resetting circuit breakers...")
        try:
            circuit_breaker_registry.reset_all()
            logger.info("Circuit breakers reset")
        except Exception as e:
            logger.error(f"Error resetting circuit breakers: {e}")
    
    def cleanup_temp_files():
        """Clean up temporary files"""
        logger.info("Cleaning up temporary files...")
        try:
            # Add temp file cleanup logic here
            temp_dir = os.path.join(os.getcwd(), "temp")
            if os.path.exists(temp_dir):
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)
                logger.info("Temporary files cleaned up")
        except Exception as e:
            logger.error(f"Error cleaning up temp files: {e}")
    
    async def stop_background_tasks():
        """Stop background tasks"""
        logger.info("Stopping background tasks...")
        try:
            # Stop session cleanup task
            await session_manager.stop_cleanup_task()
            logger.info("Background tasks stopped")
        except Exception as e:
            logger.error(f"Error stopping background tasks: {e}")
    
    def flush_logs():
        """Flush all logs"""
        logger.info("Flushing logs...")
        try:
            # Force log flush
            for handler in logger.logger.handlers:
                handler.flush()
            logger.info("Logs flushed")
        except Exception as e:
            logger.error(f"Error flushing logs: {e}")
    
    # Register handlers with priorities (higher = executed first)
    shutdown_manager.register_shutdown_handler(cleanup_sessions, priority=100)
    shutdown_manager.register_shutdown_handler(stop_background_tasks, priority=90)
    shutdown_manager.register_shutdown_handler(cleanup_circuit_breakers, priority=80)
    shutdown_manager.register_shutdown_handler(flush_logs, priority=70)
    shutdown_manager.register_shutdown_handler(cleanup_temp_files, priority=60)

# Initialize default handlers
register_default_handlers()

class GracefulContextManager:
    """Context manager for operations that need graceful cleanup"""
    
    def __init__(self, operation_name: str, cleanup_func: Optional[Callable] = None):
        self.operation_name = operation_name
        self.cleanup_func = cleanup_func
        self.start_time = None
    
    async def __aenter__(self):
        self.start_time = time.time()
        logger.info(f"Starting operation: {self.operation_name}")
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        duration = time.time() - self.start_time
        
        if exc_type is None:
            logger.info(f"Operation completed successfully: {self.operation_name} ({duration:.2f}s)")
        else:
            logger.error(f"Operation failed: {self.operation_name} ({duration:.2f}s) - {exc_val}")
        
        if self.cleanup_func:
            try:
                if asyncio.iscoroutinefunction(self.cleanup_func):
                    await self.cleanup_func()
                else:
                    self.cleanup_func()
                logger.debug(f"Cleanup completed for: {self.operation_name}")
            except Exception as e:
                logger.error(f"Cleanup failed for {self.operation_name}: {e}")
        
        return False  # Don't suppress exceptions

def with_graceful_shutdown(operation_name: str, cleanup_func: Optional[Callable] = None):
    """Decorator for graceful shutdown support"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            async with GracefulContextManager(operation_name, cleanup_func):
                return await func(*args, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # For sync functions, we can't use async context manager
            start_time = time.time()
            try:
                logger.info(f"Starting operation: {operation_name}")
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.info(f"Operation completed: {self.operation_name} ({duration:.2f}s)")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(f"Operation failed: {operation_name} ({duration:.2f}s) - {e}")
                if cleanup_func:
                    cleanup_func()
                raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

# Import wraps for decorator
from functools import wraps

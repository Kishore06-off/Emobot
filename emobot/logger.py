import logging
import os
import sys
from datetime import datetime
from typing import Optional
from emobot.config_validator import config_validator

class EmobotLogger:
    """Structured logging framework for Emobot"""
    
    def __init__(self):
        self.log_level = config_validator.get_config_value("EMOBOT_LOG_LEVEL", "INFO").upper()
        self.log_file = None
        self._setup_logger()
    
    def _setup_logger(self):
        """Setup logger with appropriate level and handlers"""
        # Create logger
        self.logger = logging.getLogger("emobot")
        self.logger.setLevel(getattr(logging, self.log_level, logging.INFO))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, self.log_level, logging.INFO))
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler (optional)
        log_file_path = config_validator.get_config_value("EMOBOT_LOG_FILE", None)
        if log_file_path:
            try:
                file_handler = logging.FileHandler(log_file_path)
                file_handler.setLevel(logging.DEBUG)  # File gets all logs
                file_handler.setFormatter(formatter)
                self.logger.addHandler(file_handler)
                self.log_file = log_file_path
            except Exception as e:
                print(f"Warning: Could not create log file {log_file_path}: {e}")
    
    def debug(self, message: str, session_id: Optional[str] = None, **kwargs):
        """Log debug message"""
        self._log(logging.DEBUG, message, session_id, **kwargs)
    
    def info(self, message: str, session_id: Optional[str] = None, **kwargs):
        """Log info message"""
        self._log(logging.INFO, message, session_id, **kwargs)
    
    def warning(self, message: str, session_id: Optional[str] = None, **kwargs):
        """Log warning message"""
        self._log(logging.WARNING, message, session_id, **kwargs)
    
    def error(self, message: str, session_id: Optional[str] = None, **kwargs):
        """Log error message"""
        self._log(logging.ERROR, message, session_id, **kwargs)
    
    def critical(self, message: str, session_id: Optional[str] = None, **kwargs):
        """Log critical message"""
        self._log(logging.CRITICAL, message, session_id, **kwargs)
    
    def _log(self, level: int, message: str, session_id: Optional[str] = None, **kwargs):
        """Internal logging method with structured data"""
        # Add session ID if provided
        if session_id:
            message = f"[{session_id[:8]}...] {message}"
        
        # Add extra context if provided
        extra = {}
        if kwargs:
            extra.update(kwargs)
        
        self.logger.log(level, message, extra=extra)
    
    def log_session_event(self, event_type: str, session_id: str, **kwargs):
        """Log session-specific events"""
        message = f"Session {event_type}"
        if 'user_text' in kwargs:
            message += f" - User: '{kwargs['user_text'][:50]}...'"
        if 'emotion_state' in kwargs:
            state = kwargs['emotion_state']
            dominant = max(
                ((key, value) for key, value in state.items() if isinstance(value, (int, float))),
                key=lambda x: x[1]
            )[0]
            message += f" - Dominant: {dominant}"
        
        self.info(message, session_id=session_id, event_type=event_type, **kwargs)
    
    def log_api_error(self, error: str, endpoint: str, session_id: Optional[str] = None):
        """Log API errors"""
        self.error(f"API Error at {endpoint}: {error}", session_id=session_id, endpoint=endpoint)
    
    def log_database_error(self, error: str, operation: str, session_id: Optional[str] = None):
        """Log database errors"""
        self.error(f"Database Error during {operation}: {error}", session_id=session_id, operation=operation)
    
    def log_emotion_threshold(self, threshold_type: str, state: dict, session_id: str):
        """Log emotion threshold triggers"""
        self.info(f"Emotion threshold triggered: {threshold_type}", session_id=session_id, 
                threshold_type=threshold_type, state=state)
    
    def log_performance(self, operation: str, duration: float, session_id: Optional[str] = None):
        """Log performance metrics"""
        self.debug(f"Performance: {operation} took {duration:.3f}s", 
                  session_id=session_id, operation=operation, duration=duration)
    
    def log_system_event(self, event_type: str, **kwargs):
        """Log system-level events"""
        message = f"System: {event_type}"
        if 'details' in kwargs:
            message += f" - {kwargs['details']}"
        
        self.info(message, event_type=event_type, **kwargs)

# Global logger instance
logger = EmobotLogger()

# Convenience functions for backward compatibility
def log_debug(message: str, session_id: Optional[str] = None, **kwargs):
    logger.debug(message, session_id, **kwargs)

def log_info(message: str, session_id: Optional[str] = None, **kwargs):
    logger.info(message, session_id, **kwargs)

def log_warning(message: str, session_id: Optional[str] = None, **kwargs):
    logger.warning(message, session_id, **kwargs)

def log_error(message: str, session_id: Optional[str] = None, **kwargs):
    logger.error(message, session_id, **kwargs)

def log_critical(message: str, session_id: Optional[str] = None, **kwargs):
    logger.critical(message, session_id, **kwargs)

import asyncio
import random
import time
from typing import Callable, Optional, Any, Union, List
from dataclasses import dataclass
from enum import Enum
from functools import wraps
from emobot.logger import logger

class BackoffStrategy(Enum):
    EXPONENTIAL = "exponential"
    LINEAR = "linear"
    FIXED = "fixed"
    FIBONACCI = "fibonacci"

class RetryCondition(Enum):
    ANY_EXCEPTION = "any_exception"
    SPECIFIC_EXCEPTIONS = "specific_exceptions"
    CUSTOM_CONDITION = "custom_condition"

@dataclass
class RetryConfig:
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    backoff_multiplier: float = 2.0
    jitter: bool = True
    jitter_factor: float = 0.1
    retry_condition: RetryCondition = RetryCondition.ANY_EXCEPTION
    exceptions_to_retry: List[type] = None
    custom_condition: Callable[[Exception], bool] = None
    
    def __post_init__(self):
        if self.exceptions_to_retry is None:
            self.exceptions_to_retry = [Exception]

class RetryManager:
    """Advanced retry mechanism with multiple backoff strategies"""
    
    def __init__(self):
        self.retry_stats = {
            "total_retries": 0,
            "successful_retries": 0,
            "failed_retries": 0,
            "retry_details": []
        }
    
    def calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate delay based on backoff strategy"""
        if config.backoff_strategy == BackoffStrategy.EXPONENTIAL:
            delay = config.base_delay * (config.backoff_multiplier ** (attempt - 1))
        elif config.backoff_strategy == BackoffStrategy.LINEAR:
            delay = config.base_delay * attempt
        elif config.backoff_strategy == BackoffStrategy.FIXED:
            delay = config.base_delay
        elif config.backoff_strategy == BackoffStrategy.FIBONACCI:
            delay = config.base_delay * self._fibonacci(attempt)
        else:
            delay = config.base_delay
        
        # Apply maximum delay limit
        delay = min(delay, config.max_delay)
        
        # Add jitter if enabled
        if config.jitter:
            jitter_amount = delay * config.jitter_factor
            delay += random.uniform(-jitter_amount, jitter_amount)
            delay = max(0, delay)  # Ensure non-negative
        
        return delay
    
    def _fibonacci(self, n: int) -> int:
        """Calculate nth Fibonacci number"""
        if n <= 1:
            return n
        a, b = 0, 1
        for _ in range(2, n + 1):
            a, b = b, a + b
        return b
    
    def should_retry(self, exception: Exception, attempt: int, config: RetryConfig) -> bool:
        """Determine if operation should be retried"""
        if attempt >= config.max_attempts:
            return False
        
        if config.retry_condition == RetryCondition.ANY_EXCEPTION:
            return True
        elif config.retry_condition == RetryCondition.SPECIFIC_EXCEPTIONS:
            return any(isinstance(exception, exc_type) for exc_type in config.exceptions_to_retry)
        elif config.retry_condition == RetryCondition.CUSTOM_CONDITION:
            return config.custom_condition(exception)
        
        return False
    
    async def execute_with_retry(self, func: Callable, *args, config: Optional[RetryConfig] = None, **kwargs) -> Any:
        """Execute function with retry logic"""
        if config is None:
            config = RetryConfig()
        
        last_exception = None
        attempt = 1
        start_time = time.time()
        
        while attempt <= config.max_attempts:
            try:
                logger.debug(f"Attempt {attempt}/{config.max_attempts} for {func.__name__}")
                
                # Execute the function
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                
                # Success - record statistics and return result
                duration = time.time() - start_time
                if attempt > 1:
                    self.retry_stats["successful_retries"] += 1
                    logger.info(f"Operation succeeded after {attempt} attempts in {duration:.2f}s")
                
                return result
                
            except Exception as e:
                last_exception = e
                logger.warning(f"Attempt {attempt} failed: {e}")
                
                # Check if we should retry
                if not self.should_retry(e, attempt, config):
                    logger.error(f"Retry condition not met for exception: {e}")
                    break
                
                # Calculate delay and wait
                if attempt < config.max_attempts:
                    delay = self.calculate_delay(attempt, config)
                    logger.debug(f"Waiting {delay:.2f}s before retry...")
                    await asyncio.sleep(delay)
                
                attempt += 1
        
        # All attempts failed
        duration = time.time() - start_time
        self.retry_stats["failed_retries"] += 1
        
        error_msg = f"Operation failed after {attempt - 1} attempts in {duration:.2f}s: {last_exception}"
        logger.error(error_msg)
        
        # Record retry details
        self.retry_stats["retry_details"].append({
            "function": func.__name__,
            "attempts": attempt - 1,
            "duration": duration,
            "final_error": str(last_exception),
            "timestamp": time.time()
        })
        
        # Limit retry details history
        if len(self.retry_stats["retry_details"]) > 100:
            self.retry_stats["retry_details"].pop(0)
        
        raise last_exception
    
    def get_retry_statistics(self) -> dict:
        """Get retry statistics"""
        return self.retry_stats.copy()
    
    def reset_statistics(self):
        """Reset retry statistics"""
        self.retry_stats = {
            "total_retries": 0,
            "successful_retries": 0,
            "failed_retries": 0,
            "retry_details": []
        }

class RetryDecorator:
    """Decorator for adding retry functionality to functions"""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
        self.retry_manager = RetryManager()
    
    def __call__(self, func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            return await self.retry_manager.execute_with_retry(func, *args, config=self.config, **kwargs)
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # For sync functions, we need to run in an async context
            async def run_async():
                return await self.retry_manager.execute_with_retry(func, *args, config=self.config, **kwargs)
            
            return asyncio.run(run_async())
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

# Global retry manager
retry_manager = RetryManager()

# Convenience decorators
def retry(max_attempts: int = 3, base_delay: float = 1.0, max_delay: float = 60.0,
          backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL,
          exceptions: Optional[List[type]] = None):
    """Decorator for retry functionality"""
    config = RetryConfig(
        max_attempts=max_attempts,
        base_delay=base_delay,
        max_delay=max_delay,
        backoff_strategy=backoff_strategy,
        exceptions_to_retry=exceptions or [Exception]
    )
    return RetryDecorator(config)

def retry_on_specific_exceptions(exceptions: List[type], max_attempts: int = 3,
                                base_delay: float = 1.0):
    """Retry only on specific exceptions"""
    config = RetryConfig(
        max_attempts=max_attempts,
        base_delay=base_delay,
        retry_condition=RetryCondition.SPECIFIC_EXCEPTIONS,
        exceptions_to_retry=exceptions
    )
    return RetryDecorator(config)

def retry_with_condition(condition: Callable[[Exception], bool], max_attempts: int = 3,
                       base_delay: float = 1.0):
    """Retry based on custom condition"""
    config = RetryConfig(
        max_attempts=max_attempts,
        base_delay=base_delay,
        retry_condition=RetryCondition.CUSTOM_CONDITION,
        custom_condition=condition
    )
    return RetryDecorator(config)

# Context manager for retry operations
class RetryContext:
    """Context manager for retry operations"""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
        self.retry_manager = RetryManager()
    
    async def execute(self, func: Callable, *args, **kwargs):
        """Execute function with retry"""
        return await self.retry_manager.execute_with_retry(func, *args, config=self.config, **kwargs)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return False  # Don't suppress exceptions

# Usage examples:
# @retry(max_attempts=3, base_delay=2.0)
# async def api_call():
#     pass
#
# @retry_on_specific_exceptions([ConnectionError, TimeoutError], max_attempts=5)
# async def network_operation():
#     pass
#
# @retry_with_condition(lambda e: "timeout" in str(e).lower())
# async def conditional_retry():
#     pass

import asyncio
import time
import psutil
import gc
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from collections import deque
from functools import wraps
from emobot.logger import logger
from monitoring_system import monitoring_system, MetricType

@dataclass
class PerformanceMetric:
    name: str
    value: float
    timestamp: float
    duration: Optional[float] = None
    memory_usage: Optional[float] = None
    cpu_usage: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class PerformanceProfile:
    function_name: str
    total_calls: int
    total_duration: float
    avg_duration: float
    min_duration: float
    max_duration: float
    memory_peak: float
    cpu_peak: float
    error_rate: float
    last_called: float

class PerformanceMonitor:
    """Advanced performance monitoring and optimization system"""
    
    def __init__(self):
        self.metrics: Dict[str, deque] = {}
        self.profiles: Dict[str, PerformanceProfile] = {}
        self.slow_query_threshold = 1.0  # seconds
        self.memory_threshold = 100 * 1024 * 1024  # 100MB
        self.cpu_threshold = 80.0  # percentage
        self.max_metrics_history = 1000
        self.monitoring_enabled = True
        self.optimization_suggestions: List[str] = []
        
        # Performance tracking
        self.active_requests: Dict[str, float] = {}  # request_id -> start_time
        self.memory_snapshots: deque = deque(maxlen=100)
        self.cpu_snapshots: deque = deque(maxlen=100)
        
        # Register performance metrics
        self._register_performance_metrics()
    
    def _register_performance_metrics(self):
        """Register performance-related metrics"""
        monitoring_system.register_metric("function_duration", MetricType.HISTOGRAM, "seconds")
        monitoring_system.register_metric("memory_usage_mb", MetricType.GAUGE, "megabytes")
        monitoring_system.register_metric("cpu_usage_percent", MetricType.GAUGE, "percentage")
        monitoring_system.register_metric("active_requests", MetricType.GAUGE, "count")
        monitoring_system.register_metric("gc_collections", MetricType.COUNTER, "collections")
    
    def start_request_tracking(self, request_id: str):
        """Start tracking a request"""
        self.active_requests[request_id] = time.time()
        monitoring_system.set_gauge("active_requests", len(self.active_requests))
    
    def end_request_tracking(self, request_id: str) -> Optional[float]:
        """End tracking a request and return duration"""
        if request_id in self.active_requests:
            start_time = self.active_requests.pop(request_id)
            duration = time.time() - start_time
            monitoring_system.set_gauge("active_requests", len(self.active_requests))
            return duration
        return None
    
    def record_performance_metric(self, name: str, value: float, duration: Optional[float] = None,
                                metadata: Optional[Dict[str, Any]] = None):
        """Record a performance metric"""
        if not self.monitoring_enabled:
            return
        
        # Get current system stats
        memory_usage = None
        cpu_usage = None
        
        try:
            memory_usage = psutil.Process().memory_info().rss
            cpu_usage = psutil.cpu_percent()
        except:
            pass
        
        metric = PerformanceMetric(
            name=name,
            value=value,
            timestamp=time.time(),
            duration=duration,
            memory_usage=memory_usage,
            cpu_usage=cpu_usage,
            metadata=metadata or {}
        )
        
        # Store in metrics history
        if name not in self.metrics:
            self.metrics[name] = deque(maxlen=self.max_metrics_history)
        self.metrics[name].append(metric)
        
        # Update monitoring system
        if duration:
            monitoring_system.record_timer("function_duration", duration)
        if memory_usage:
            monitoring_system.set_gauge("memory_usage_mb", memory_usage / 1024 / 1024)
        if cpu_usage:
            monitoring_system.set_gauge("cpu_usage_percent", cpu_usage)
        
        # Check for performance issues
        self._check_performance_thresholds(metric)
    
    def _check_performance_thresholds(self, metric: PerformanceMetric):
        """Check if metric exceeds performance thresholds"""
        issues = []
        
        # Check duration threshold
        if metric.duration and metric.duration > self.slow_query_threshold:
            issues.append(f"Slow operation: {metric.name} took {metric.duration:.2f}s")
        
        # Check memory threshold
        if metric.memory_usage and metric.memory_usage > self.memory_threshold:
            issues.append(f"High memory usage: {metric.memory_usage / 1024 / 1024:.1f}MB")
        
        # Check CPU threshold
        if metric.cpu_usage and metric.cpu_usage > self.cpu_threshold:
            issues.append(f"High CPU usage: {metric.cpu_usage:.1f}%")
        
        # Create alerts for performance issues
        for issue in issues:
            from monitoring_system import AlertLevel
            monitoring_system.create_alert(
                name="performance_issue",
                level=AlertLevel.WARNING,
                message=issue,
                source="performance_monitor",
                metadata={
                    "metric_name": metric.name,
                    "timestamp": metric.timestamp
                }
            )
    
    def update_function_profile(self, function_name: str, duration: float, 
                               memory_usage: Optional[float] = None, 
                               cpu_usage: Optional[float] = None,
                               error_occurred: bool = False):
        """Update function performance profile"""
        if function_name not in self.profiles:
            self.profiles[function_name] = PerformanceProfile(
                function_name=function_name,
                total_calls=0,
                total_duration=0.0,
                avg_duration=0.0,
                min_duration=float('inf'),
                max_duration=0.0,
                memory_peak=0.0,
                cpu_peak=0.0,
                error_rate=0.0,
                last_called=time.time()
            )
        
        profile = self.profiles[function_name]
        profile.total_calls += 1
        profile.total_duration += duration
        profile.avg_duration = profile.total_duration / profile.total_calls
        profile.min_duration = min(profile.min_duration, duration)
        profile.max_duration = max(profile.max_duration, duration)
        profile.last_called = time.time()
        
        if memory_usage:
            profile.memory_peak = max(profile.memory_peak, memory_usage)
        
        if cpu_usage:
            profile.cpu_peak = max(profile.cpu_peak, cpu_usage)
        
        # Update error rate (simple moving average)
        if error_occurred:
            profile.error_rate = profile.error_rate * 0.9 + 0.1  # Increase error rate
        else:
            profile.error_rate = profile.error_rate * 0.9  # Decrease error rate
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary"""
        summary = {
            "active_requests": len(self.active_requests),
            "function_profiles": {},
            "system_metrics": self._get_system_metrics(),
            "optimization_suggestions": self.optimization_suggestions
        }
        
        # Add function profiles
        for name, profile in self.profiles.items():
            summary["function_profiles"][name] = {
                "total_calls": profile.total_calls,
                "avg_duration": profile.avg_duration,
                "min_duration": profile.min_duration,
                "max_duration": profile.max_duration,
                "memory_peak_mb": profile.memory_peak / 1024 / 1024 if profile.memory_peak else 0,
                "cpu_peak": profile.cpu_peak,
                "error_rate": profile.error_rate,
                "last_called": profile.last_called
            }
        
        return summary
    
    def _get_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics"""
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            
            return {
                "memory_rss_mb": memory_info.rss / 1024 / 1024,
                "memory_vms_mb": memory_info.vms / 1024 / 1024,
                "cpu_percent": process.cpu_percent(),
                "num_threads": process.num_threads(),
                "open_files": process.num_fds() if hasattr(process, 'num_fds') else 0,
                "system_memory_percent": psutil.virtual_memory().percent,
                "system_cpu_percent": psutil.cpu_percent()
            }
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {}
    
    def generate_optimization_suggestions(self) -> List[str]:
        """Generate performance optimization suggestions"""
        suggestions = []
        
        # Analyze function profiles
        for name, profile in self.profiles.items():
            if profile.avg_duration > 2.0:
                suggestions.append(f"Consider optimizing {name}: average duration {profile.avg_duration:.2f}s")
            
            if profile.memory_peak > 50 * 1024 * 1024:  # 50MB
                suggestions.append(f"High memory usage in {name}: {profile.memory_peak / 1024 / 1024:.1f}MB")
            
            if profile.error_rate > 0.1:  # 10% error rate
                suggestions.append(f"High error rate in {name}: {profile.error_rate:.1%}")
        
        # System-level suggestions
        system_metrics = self._get_system_metrics()
        if system_metrics.get("system_memory_percent", 0) > 85:
            suggestions.append("High system memory usage detected")
        
        if system_metrics.get("system_cpu_percent", 0) > 80:
            suggestions.append("High system CPU usage detected")
        
        # Memory management suggestions
        if len(self.memory_snapshots) > 10:
            recent_memory = list(self.memory_snapshots)[-10:]
            if max(recent_memory) - min(recent_memory) > 100 * 1024 * 1024:  # 100MB variation
                suggestions.append("Consider implementing memory optimization")
        
        self.optimization_suggestions = suggestions
        return suggestions
    
    async def run_performance_optimization(self):
        """Run automatic performance optimizations"""
        logger.info("Running performance optimization...")
        
        # Garbage collection
        before_memory = self._get_system_metrics().get("memory_rss_mb", 0)
        gc.collect()
        after_memory = self._get_system_metrics().get("memory_rss_mb", 0)
        
        memory_freed = before_memory - after_memory
        if memory_freed > 1:  # More than 1MB freed
            logger.info(f"Garbage collection freed {memory_freed:.1f}MB")
            monitoring_system.record_metric("gc_memory_freed_mb", memory_freed)
        
        # Record GC collection
        monitoring_system.increment_counter("gc_collections")
        
        # Generate optimization suggestions
        suggestions = self.generate_optimization_suggestions()
        if suggestions:
            logger.info(f"Generated {len(suggestions)} optimization suggestions")
    
    def enable_monitoring(self):
        """Enable performance monitoring"""
        self.monitoring_enabled = True
        logger.info("Performance monitoring enabled")
    
    def disable_monitoring(self):
        """Disable performance monitoring"""
        self.monitoring_enabled = False
        logger.info("Performance monitoring disabled")
    
    def reset_metrics(self):
        """Reset all performance metrics"""
        self.metrics.clear()
        self.profiles.clear()
        self.active_requests.clear()
        self.memory_snapshots.clear()
        self.cpu_snapshots.clear()
        logger.info("Performance metrics reset")

class PerformanceDecorator:
    """Decorator for automatic performance monitoring"""
    
    def __init__(self, name: Optional[str] = None, track_memory: bool = True, 
                 track_cpu: bool = True, slow_threshold: Optional[float] = None):
        self.name = name
        self.track_memory = track_memory
        self.track_cpu = track_cpu
        self.slow_threshold = slow_threshold
    
    def __call__(self, func):
        name = self.name or f"{func.__module__}.{func.__name__}"
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not performance_monitor.monitoring_enabled:
                return await func(*args, **kwargs)
            
            start_time = time.time()
            memory_before = None
            cpu_before = None
            
            # Get initial metrics
            if self.track_memory:
                try:
                    memory_before = psutil.Process().memory_info().rss
                except:
                    pass
            
            if self.track_cpu:
                try:
                    cpu_before = psutil.cpu_percent()
                except:
                    pass
            
            error_occurred = False
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                error_occurred = True
                raise
            finally:
                end_time = time.time()
                duration = end_time - start_time
                
                memory_after = None
                cpu_after = None
                
                if self.track_memory:
                    try:
                        memory_after = psutil.Process().memory_info().rss
                    except:
                        pass
                
                if self.track_cpu:
                    try:
                        cpu_after = psutil.cpu_percent()
                    except:
                        pass
                
                # Record metrics
                performance_monitor.record_performance_metric(
                    name=name,
                    value=1.0,  # Success indicator
                    duration=duration,
                    metadata={"args_count": len(args) + len(kwargs)}
                )
                
                # Update profile
                memory_usage = memory_after if memory_after else memory_before
                cpu_usage = cpu_after if cpu_after else cpu_before
                
                performance_monitor.update_function_profile(
                    function_name=name,
                    duration=duration,
                    memory_usage=memory_usage,
                    cpu_usage=cpu_usage,
                    error_occurred=error_occurred
                )
                
                # Check slow threshold
                if self.slow_threshold and duration > self.slow_threshold:
                    from monitoring_system import AlertLevel
                    monitoring_system.create_alert(
                        name="slow_function",
                        level=AlertLevel.WARNING,
                        message=f"Slow function detected: {name} took {duration:.2f}s",
                        source="performance_monitor",
                        metadata={"function": name, "duration": duration}
                    )
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not performance_monitor.monitoring_enabled:
                return func(*args, **kwargs)
            
            start_time = time.time()
            memory_before = None
            cpu_before = None
            
            if self.track_memory:
                try:
                    memory_before = psutil.Process().memory_info().rss
                except:
                    pass
            
            if self.track_cpu:
                try:
                    cpu_before = psutil.cpu_percent()
                except:
                    pass
            
            error_occurred = False
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                error_occurred = True
                raise
            finally:
                end_time = time.time()
                duration = end_time - start_time
                
                memory_after = None
                cpu_after = None
                
                if self.track_memory:
                    try:
                        memory_after = psutil.Process().memory_info().rss
                    except:
                        pass
                
                if self.track_cpu:
                    try:
                        cpu_after = psutil.cpu_percent()
                    except:
                        pass
                
                # Record metrics
                performance_monitor.record_performance_metric(
                    name=name,
                    value=1.0,
                    duration=duration,
                    metadata={"args_count": len(args) + len(kwargs)}
                )
                
                # Update profile
                memory_usage = memory_after if memory_after else memory_before
                cpu_usage = cpu_after if cpu_after else cpu_before
                
                performance_monitor.update_function_profile(
                    function_name=name,
                    duration=duration,
                    memory_usage=memory_usage,
                    cpu_usage=cpu_usage,
                    error_occurred=error_occurred
                )
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

# Global performance monitor
performance_monitor = PerformanceMonitor()

# Convenience decorators
def monitor_performance(name: Optional[str] = None, slow_threshold: Optional[float] = None):
    """Decorator for performance monitoring"""
    return PerformanceDecorator(name=name, slow_threshold=slow_threshold)

def track_memory_usage(name: Optional[str] = None):
    """Decorator specifically for memory tracking"""
    return PerformanceDecorator(name=name, track_memory=True, track_cpu=False)

def track_cpu_usage(name: Optional[str] = None):
    """Decorator specifically for CPU tracking"""
    return PerformanceDecorator(name=name, track_memory=False, track_cpu=True)

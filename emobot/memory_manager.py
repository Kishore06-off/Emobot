"""
Memory Management System for Emobot
Provides centralized memory monitoring and cleanup
"""

import gc
import time
import threading
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from collections import defaultdict, deque
import psutil
import os

@dataclass
class MemoryStats:
    """Memory usage statistics"""
    total_memory_mb: float
    used_memory_mb: float
    available_memory_mb: float
    process_memory_mb: float
    object_count: int
    gc_stats: Dict[str, int]
    timestamp: float

class MemoryManager:
    """Centralized memory management system"""
    
    def __init__(self, max_memory_mb: float = 512.0, cleanup_interval: int = 60):
        self.max_memory_mb = max_memory_mb
        self.cleanup_interval = cleanup_interval
        self.memory_history: deque = deque(maxlen=100)
        self.object_registry: Dict[str, List[Any]] = defaultdict(list)
        self.cleanup_callbacks: List[Callable] = []
        self._cleanup_thread = None
        self._running = False
        self._lock = threading.Lock()
        
        # Memory thresholds
        self.warning_threshold = 0.8  # 80% of max memory
        self.critical_threshold = 0.9  # 90% of max memory
        
    def start_monitoring(self):
        """Start memory monitoring in background thread"""
        if self._running:
            return
        
        self._running = True
        self._cleanup_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self._cleanup_thread.start()
    
    def stop_monitoring(self):
        """Stop memory monitoring"""
        self._running = False
        if self._cleanup_thread:
            self._cleanup_thread.join(timeout=5)
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self._running:
            try:
                stats = self.get_memory_stats()
                self.memory_history.append(stats)
                
                # Check thresholds
                memory_ratio = stats.process_memory_mb / self.max_memory_mb
                
                if memory_ratio > self.critical_threshold:
                    self._emergency_cleanup()
                elif memory_ratio > self.warning_threshold:
                    self._preventive_cleanup()
                
                # Sleep for cleanup interval
                time.sleep(self.cleanup_interval)
                
            except Exception as e:
                print(f"Memory monitoring error: {e}")
                time.sleep(10)  # Short delay before retry
    
    def get_memory_stats(self) -> MemoryStats:
        """Get current memory statistics"""
        try:
            # System memory
            memory_info = psutil.virtual_memory()
            
            # Process memory
            process = psutil.Process()
            process_memory = process.memory_info().rss / 1024 / 1024  # Convert to MB
            
            # GC stats
            gc_stats = gc.get_stats()
            
            # Object count approximation
            object_count = len(gc.get_objects())
            
            return MemoryStats(
                total_memory_mb=memory_info.total / 1024 / 1024,
                used_memory_mb=memory_info.used / 1024 / 1024,
                available_memory_mb=memory_info.available / 1024 / 1024,
                process_memory_mb=process_memory,
                object_count=object_count,
                gc_stats=gc_stats,
                timestamp=time.time()
            )
            
        except Exception as e:
            print(f"Error getting memory stats: {e}")
            return MemoryStats(0, 0, 0, 0, 0, {}, time.time())
    
    def register_object(self, category: str, obj: Any) -> str:
        """Register an object for tracking"""
        with self._lock:
            object_id = f"{category}_{len(self.object_registry[category])}"
            self.object_registry[category].append((object_id, obj))
            return object_id
    
    def unregister_object(self, category: str, object_id: str) -> bool:
        """Unregister an object"""
        with self._lock:
            objects = self.object_registry[category]
            for i, (oid, obj) in enumerate(objects):
                if oid == object_id:
                    objects.pop(i)
                    return True
            return False
    
    def register_cleanup_callback(self, callback: Callable):
        """Register a cleanup callback"""
        self.cleanup_callbacks.append(callback)
    
    def _preventive_cleanup(self):
        """Perform preventive cleanup when memory usage is high"""
        print("Performing preventive memory cleanup...")
        
        # Run garbage collection
        collected = gc.collect()
        print(f"Garbage collection collected {collected} objects")
        
        # Run cleanup callbacks
        for callback in self.cleanup_callbacks:
            try:
                callback()
            except Exception as e:
                print(f"Cleanup callback error: {e}")
        
        # Clear old object references
        self._cleanup_old_objects()
    
    def _emergency_cleanup(self):
        """Perform emergency cleanup when memory is critical"""
        print("EMERGENCY: Performing aggressive memory cleanup!")
        
        # Aggressive garbage collection
        for _ in range(3):
            collected = gc.collect()
            if collected == 0:
                break
        
        # Clear all object registries
        with self._lock:
            for category in list(self.object_registry.keys()):
                self.object_registry[category].clear()
        
        # Run all cleanup callbacks
        for callback in self.cleanup_callbacks:
            try:
                callback()
            except Exception as e:
                print(f"Emergency cleanup callback error: {e}")
        
        # Force memory release if possible
        try:
            import ctypes
            libc = ctypes.CDLL("libc.so.6")
            libc.malloc_trim(0)
        except:
            pass  # Not available on all systems
    
    def _cleanup_old_objects(self):
        """Clean up old object references"""
        with self._lock:
            current_time = time.time()
            max_age = 3600  # 1 hour
            
            for category in list(self.object_registry.keys()):
                objects = self.object_registry[category]
                # Keep only recent objects (simplified - in real implementation, track timestamps)
                if len(objects) > 100:
                    # Keep only the last 100 objects
                    self.object_registry[category] = objects[-100:]
    
    def get_memory_summary(self) -> Dict[str, Any]:
        """Get memory usage summary"""
        if not self.memory_history:
            self.memory_history.append(self.get_memory_stats())
        
        latest = self.memory_history[-1]
        avg_memory = sum(h.process_memory_mb for h in self.memory_history) / len(self.memory_history)
        max_memory = max(h.process_memory_mb for h in self.memory_history)
        
        return {
            "current_memory_mb": latest.process_memory_mb,
            "average_memory_mb": avg_memory,
            "peak_memory_mb": max_memory,
            "max_allowed_mb": self.max_memory_mb,
            "memory_usage_ratio": latest.process_memory_mb / self.max_memory_mb,
            "object_categories": {cat: len(objs) for cat, objs in self.object_registry.items()},
            "gc_collections": sum(stat.get('collections', 0) for stat in latest.gc_stats),
            "monitoring_active": self._running
        }
    
    def force_cleanup(self):
        """Force immediate cleanup"""
        self._preventive_cleanup()
    
    def set_memory_limit(self, max_memory_mb: float):
        """Update memory limit"""
        self.max_memory_mb = max_memory_mb

# Global memory manager instance
memory_manager = MemoryManager()

# Decorator for memory-aware functions
def memory_monitor(category: str = "function"):
    """Decorator to monitor memory usage of functions"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Register function call
            start_stats = memory_manager.get_memory_stats()
            
            try:
                result = func(*args, **kwargs)
                
                # Check memory increase
                end_stats = memory_manager.get_memory_stats()
                memory_increase = end_stats.process_memory_mb - start_stats.process_memory_mb
                
                if memory_increase > 10:  # More than 10MB increase
                    print(f"High memory usage detected in {func.__name__}: {memory_increase:.2f}MB increase")
                
                return result
                
            except Exception as e:
                print(f"Error in {func.__name__}: {e}")
                # Force cleanup on error
                memory_manager.force_cleanup()
                raise
        
        return wrapper
    return decorator

# Context manager for memory-intensive operations
class MemoryContext:
    """Context manager for memory-intensive operations"""
    
    def __init__(self, operation_name: str, max_memory_mb: float = 100.0):
        self.operation_name = operation_name
        self.max_memory_mb = max_memory_mb
        self.start_stats = None
    
    def __enter__(self):
        self.start_stats = memory_manager.get_memory_stats()
        print(f"Starting memory-intensive operation: {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        end_stats = memory_manager.get_memory_stats()
        memory_used = end_stats.process_memory_mb - self.start_stats.process_memory_mb
        
        print(f"Operation {self.operation_name} used {memory_used:.2f}MB")
        
        if memory_used > self.max_memory_mb:
            print(f"Memory usage exceeded limit for {self.operation_name}, forcing cleanup")
            memory_manager.force_cleanup()
        
        return False  # Don't suppress exceptions

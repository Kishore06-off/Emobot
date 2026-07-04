"""
WebSocket Message Manager for Emobot
Provides message queuing and synchronization for stable WebSocket communication
"""

import asyncio
import json
import time
import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from collections import deque
from enum import Enum
import uuid

class MessagePriority(Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class QueuedMessage:
    """Message in the queue"""
    id: str
    message: Dict[str, Any]
    priority: MessagePriority
    timestamp: float
    retry_count: int = 0
    max_retries: int = 3
    timeout: float = 30.0
    callback: Optional[Callable] = None

@dataclass
class WebSocketStats:
    """WebSocket connection statistics"""
    total_messages: int = 0
    successful_messages: int = 0
    failed_messages: int = 0
    average_processing_time: float = 0.0
    queue_size: int = 0
    active_connections: int = 0
    peak_queue_size: int = 0

class WebSocketManager:
    """Manages WebSocket connections with message queuing"""
    
    def __init__(self, max_queue_size: int = 1000, processing_workers: int = 4):
        self.max_queue_size = max_queue_size
        self.processing_workers = processing_workers
        
        # Message queues by priority
        self.queues: Dict[MessagePriority, deque] = {
            MessagePriority.CRITICAL: deque(maxlen=max_queue_size // 4),
            MessagePriority.HIGH: deque(maxlen=max_queue_size // 4),
            MessagePriority.NORMAL: deque(maxlen=max_queue_size // 2),
            MessagePriority.LOW: deque(maxlen=max_queue_size // 4)
        }
        
        # Active connections
        self.connections: Dict[str, Any] = {}  # session_id -> WebSocket
        self.connection_locks: Dict[str, asyncio.Lock] = {}
        
        # Processing state
        self.processing_queue = asyncio.Queue(maxsize=max_queue_size)
        self.workers: List[asyncio.Task] = []
        self.running = False
        
        # Statistics
        self.stats = WebSocketStats()
        self.stats_lock = asyncio.Lock()
        
        # Message tracking for deduplication
        self.processed_messages: Dict[str, float] = {}
        self.dedup_window = 60.0  # 1 minute window
        
        # Rate limiting per connection
        self.connection_rate_limits: Dict[str, List[float]] = {}
        self.rate_limit_window = 60.0  # 1 minute
        self.max_messages_per_minute = 100
        
        self.logger = logging.getLogger(__name__)
    
    async def start(self):
        """Start the WebSocket manager"""
        if self.running:
            return
            
        self.running = True
        
        # Start worker tasks
        for i in range(self.processing_workers):
            worker = asyncio.create_task(self._worker(f"worker-{i}"))
            self.workers.append(worker)
        
        # Start cleanup task
        cleanup_task = asyncio.create_task(self._cleanup_task())
        self.workers.append(cleanup_task)
        
        self.logger.info(f"WebSocket manager started with {self.processing_workers} workers")
    
    async def stop(self):
        """Stop the WebSocket manager"""
        self.running = False
        
        # Cancel all workers
        for worker in self.workers:
            worker.cancel()
        
        # Wait for workers to finish
        if self.workers:
            await asyncio.gather(*self.workers, return_exceptions=True)
        
        # Close all connections
        for session_id, websocket in self.connections.items():
            try:
                await websocket.close()
            except Exception as e:
                self.logger.error(f"Error closing connection {session_id}: {e}")
        
        self.connections.clear()
        self.connection_locks.clear()
        
        self.logger.info("WebSocket manager stopped")
    
    async def add_connection(self, session_id: str, websocket: Any):
        """Add a new WebSocket connection"""
        async with self._get_connection_lock(session_id):
            self.connections[session_id] = websocket
            self.connection_rate_limits[session_id] = []
            
        await self._update_stats()
        self.logger.info(f"WebSocket connection added: {session_id}")
    
    async def remove_connection(self, session_id: str):
        """Remove a WebSocket connection"""
        async with self._get_connection_lock(session_id):
            if session_id in self.connections:
                del self.connections[session_id]
            if session_id in self.connection_rate_limits:
                del self.connection_rate_limits[session_id]
            if session_id in self.connection_locks:
                del self.connection_locks[session_id]
        
        await self._update_stats()
        self.logger.info(f"WebSocket connection removed: {session_id}")
    
    async def queue_message(self, session_id: str, message: Dict[str, Any], 
                          priority: MessagePriority = MessagePriority.NORMAL,
                          callback: Optional[Callable] = None) -> bool:
        """Queue a message for processing"""
        # Check rate limiting
        if not await self._check_rate_limit(session_id):
            self.logger.warning(f"Rate limit exceeded for session {session_id}")
            return False
        
        # Check deduplication
        message_key = self._get_message_key(message)
        if self._is_duplicate(message_key):
            self.logger.debug(f"Duplicate message ignored: {message_key}")
            return False
        
        # Check queue capacity
        total_queue_size = sum(len(queue) for queue in self.queues.values())
        if total_queue_size >= self.max_queue_size:
            self.logger.warning(f"Message queue full for session {session_id}")
            return False
        
        # Create queued message
        queued_msg = QueuedMessage(
            id=str(uuid.uuid4()),
            message=message,
            priority=priority,
            timestamp=time.time(),
            callback=callback
        )
        
        # Add to appropriate priority queue
        self.queues[priority].append(queued_msg)
        
        # Add to processing queue
        try:
            self.processing_queue.put_nowait((session_id, queued_msg))
        except asyncio.QueueFull:
            self.logger.warning(f"Processing queue full for session {session_id}")
            return False
        
        await self._update_stats()
        return True
    
    async def _check_rate_limit(self, session_id: str) -> bool:
        """Check if connection has exceeded rate limit"""
        now = time.time()
        
        # Clean old rate limit entries
        if session_id not in self.connection_rate_limits:
            self.connection_rate_limits[session_id] = []
        
        rate_limits = self.connection_rate_limits[session_id]
        rate_limits[:] = [t for t in rate_limits if now - t < self.rate_limit_window]
        
        # Check if under limit
        return len(rate_limits) < self.max_messages_per_minute
    
    def _get_message_key(self, message: Dict[str, Any]) -> str:
        """Generate a key for message deduplication"""
        # Create a simple hash of message content
        content = json.dumps(message, sort_keys=True)
        return str(hash(content))
    
    def _is_duplicate(self, message_key: str) -> bool:
        """Check if message is a duplicate"""
        now = time.time()
        
        # Clean old entries
        old_keys = [k for k, t in self.processed_messages.items() 
                    if now - t > self.dedup_window]
        for key in old_keys:
            del self.processed_messages[key]
        
        # Check if recently processed
        if message_key in self.processed_messages:
            return now - self.processed_messages[message_key] < self.dedup_window
        
        return False
    
    async def _worker(self, worker_name: str):
        """Worker task for processing messages"""
        self.logger.info(f"WebSocket worker {worker_name} started")
        
        while self.running:
            try:
                # Get message from processing queue
                session_id, queued_msg = await asyncio.wait_for(
                    self.processing_queue.get(), 
                    timeout=1.0
                )
                
                start_time = time.time()
                
                try:
                    # Process the message
                    success = await self._process_message(session_id, queued_msg)
                    
                    # Update statistics
                    processing_time = time.time() - start_time
                    await self._update_message_stats(success, processing_time)
                    
                    # Mark as processed
                    message_key = self._get_message_key(queued_msg.message)
                    self.processed_messages[message_key] = time.time()
                    
                    # Call callback if provided
                    if queued_msg.callback:
                        try:
                            if asyncio.iscoroutinefunction(queued_msg.callback):
                                await queued_msg.callback(success, queued_msg.message)
                            else:
                                queued_msg.callback(success, queued_msg.message)
                        except Exception as e:
                            self.logger.error(f"Callback error: {e}")
                
                except Exception as e:
                    self.logger.error(f"Worker {worker_name} error: {e}")
                    
                    # Retry logic
                    if queued_msg.retry_count < queued_msg.max_retries:
                        queued_msg.retry_count += 1
                        # Re-queue with exponential backoff
                        await asyncio.sleep(2 ** queued_msg.retry_count)
                        self.processing_queue.put_nowait((session_id, queued_msg))
                    else:
                        await self._update_message_stats(False, time.time() - start_time)
                        self.logger.error(f"Message failed after {queued_msg.max_retries} retries")
                
            except asyncio.TimeoutError:
                continue  # Timeout is normal for checking running status
            except Exception as e:
                self.logger.error(f"Worker {worker_name} unexpected error: {e}")
                await asyncio.sleep(1)  # Prevent tight error loop
        
        self.logger.info(f"WebSocket worker {worker_name} stopped")
    
    async def _process_message(self, session_id: str, queued_msg: QueuedMessage) -> bool:
        """Process a single message"""
        async with self._get_connection_lock(session_id):
            if session_id not in self.connections:
                return False
            
            websocket = self.connections[session_id]
            
            try:
                # Send message
                message_data = json.dumps(queued_msg.message)
                await websocket.send_text(message_data)
                return True
                
            except Exception as e:
                self.logger.error(f"Error sending message to {session_id}: {e}")
                return False
    
    async def _cleanup_task(self):
        """Background cleanup task"""
        while self.running:
            try:
                # Clean old processed messages
                now = time.time()
                old_keys = [k for k, t in self.processed_messages.items() 
                           if now - t > self.dedup_window * 2]
                for key in old_keys:
                    del self.processed_messages[key]
                
                # Clean old rate limit entries
                for session_id in list(self.connection_rate_limits.keys()):
                    rate_limits = self.connection_rate_limits[session_id]
                    rate_limits[:] = [t for t in rate_limits if now - t < self.rate_limit_window]
                    if not rate_limits:
                        del self.connection_rate_limits[session_id]
                
                # Sleep for cleanup interval
                await asyncio.sleep(30)  # Cleanup every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Cleanup task error: {e}")
                await asyncio.sleep(30)
    
    async def _get_connection_lock(self, session_id: str) -> asyncio.Lock:
        """Get or create a connection lock"""
        if session_id not in self.connection_locks:
            self.connection_locks[session_id] = asyncio.Lock()
        return self.connection_locks[session_id]
    
    async def _update_stats(self):
        """Update WebSocket statistics"""
        async with self.stats_lock:
            self.stats.active_connections = len(self.connections)
            self.stats.queue_size = sum(len(queue) for queue in self.queues.values())
            self.stats.peak_queue_size = max(self.stats.peak_queue_size, self.stats.queue_size)
    
    async def _update_message_stats(self, success: bool, processing_time: float):
        """Update message processing statistics"""
        async with self.stats_lock:
            self.stats.total_messages += 1
            if success:
                self.stats.successful_messages += 1
            else:
                self.stats.failed_messages += 1
            
            # Update average processing time
            total_time = self.stats.average_processing_time * (self.stats.total_messages - 1) + processing_time
            self.stats.average_processing_time = total_time / self.stats.total_messages
    
    def get_stats(self) -> WebSocketStats:
        """Get current WebSocket statistics"""
        return WebSocketStats(
            total_messages=self.stats.total_messages,
            successful_messages=self.stats.successful_messages,
            failed_messages=self.stats.failed_messages,
            average_processing_time=self.stats.average_processing_time,
            queue_size=self.stats.queue_size,
            active_connections=self.stats.active_connections,
            peak_queue_size=self.stats.peak_queue_size
        )
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Get information about active connections"""
        return {
            "active_connections": len(self.connections),
            "connection_ids": list(self.connections.keys()),
            "rate_limited_connections": len([
                sid for sid, limits in self.connection_rate_limits.items()
                if len(limits) >= self.max_messages_per_minute
            ]),
            "queue_sizes": {
                priority.value: len(queue) 
                for priority, queue in self.queues.items()
            }
        }

# Global WebSocket manager instance
websocket_manager = WebSocketManager()

# Decorator for WebSocket message handling
def websocket_message(priority: MessagePriority = MessagePriority.NORMAL):
    """Decorator for WebSocket message handling"""
    def decorator(func):
        async def wrapper(session_id: str, message: Dict[str, Any], *args, **kwargs):
            # Queue the message
            success = await websocket_manager.queue_message(
                session_id, message, priority, func
            )
            
            if not success:
                raise RuntimeError(f"Failed to queue message for session {session_id}")
            
            return await func(session_id, message, *args, **kwargs)
        return wrapper
    return decorator

"""
Database Connection Pool for Emobot
Provides efficient connection management for concurrent users
"""

import asyncio
import time
import logging
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager
from dataclasses import dataclass
import sqlite3
import aiosqlite
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

@dataclass
class PoolStats:
    """Database pool statistics"""
    total_connections: int
    active_connections: int
    idle_connections: int
    waiting_requests: int
    total_created: int
    total_closed: int
    peak_connections: int

class AsyncConnectionPool:
    """Asynchronous database connection pool"""
    
    def __init__(self, database_url: str, min_connections: int = 2, 
                 max_connections: int = 20, connection_timeout: float = 30.0):
        self.database_url = database_url
        self.min_connections = min_connections
        self.max_connections = max_connections
        self.connection_timeout = connection_timeout
        
        # Pool state
        self._pool: asyncio.Queue = asyncio.Queue(maxsize=max_connections)
        self._active_connections: set = set()
        self._waiting_requests: asyncio.Queue = asyncio.Queue()
        
        # Statistics
        self.stats = PoolStats(
            total_connections=0,
            active_connections=0,
            idle_connections=0,
            waiting_requests=0,
            total_created=0,
            total_closed=0,
            peak_connections=0
        )
        
        self._engine = None
        self._session_factory = None
        self._initialized = False
        self._lock = asyncio.Lock()
        
    async def initialize(self):
        """Initialize the connection pool"""
        if self._initialized:
            return
            
        async with self._lock:
            if self._initialized:
                return
                
            # Create async engine
            self._engine = create_async_engine(
                self.database_url,
                poolclass=StaticPool,
                pool_pre_ping=True,
                pool_recycle=3600,  # Recycle connections every hour
                echo=False
            )
            
            # Create session factory
            self._session_factory = async_sessionmaker(
                self._engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Create initial connections
            for _ in range(self.min_connections):
                await self._create_connection()
                
            self._initialized = True
            logging.info(f"Database connection pool initialized with {self.min_connections} connections")
    
    async def _create_connection(self) -> AsyncSession:
        """Create a new database connection"""
        if self.stats.total_connections >= self.max_connections:
            raise RuntimeError("Maximum connections reached")
            
        session = self._session_factory()
        self.stats.total_created += 1
        self.stats.total_connections += 1
        self.stats.idle_connections += 1
        
        return session
    
    @asynccontextmanager
    async def get_connection(self):
        """Get a connection from the pool"""
        if not self._initialized:
            await self.initialize()
            
        connection = None
        try:
            # Try to get from pool
            try:
                connection = self._pool.get_nowait()
                self.stats.idle_connections -= 1
            except asyncio.QueueEmpty:
                # No idle connections, create new one if possible
                if self.stats.total_connections < self.max_connections:
                    connection = await self._create_connection()
                else:
                    # Wait for an available connection
                    self.stats.waiting_requests += 1
                    connection = await asyncio.wait_for(
                        self._pool.get(), 
                        timeout=self.connection_timeout
                    )
                    self.stats.waiting_requests -= 1
            
            # Track active connection
            self._active_connections.add(connection)
            self.stats.active_connections += 1
            
            # Update peak
            if self.stats.active_connections > self.stats.peak_connections:
                self.stats.peak_connections = self.stats.active_connections
                
            yield connection
            
        except asyncio.TimeoutError:
            raise RuntimeError("Connection timeout - database is too busy")
        except Exception as e:
            logging.error(f"Error getting database connection: {e}")
            raise
        finally:
            # Return connection to pool
            if connection:
                self._active_connections.discard(connection)
                self.stats.active_connections -= 1
                
                try:
                    # Put connection back in pool
                    self._pool.put_nowait(connection)
                    self.stats.idle_connections += 1
                except asyncio.QueueFull:
                    # Pool is full, close the connection
                    await self._close_connection(connection)
    
    async def _close_connection(self, connection: AsyncSession):
        """Close a database connection"""
        try:
            await connection.close()
            self.stats.total_connections -= 1
            self.stats.total_closed += 1
        except Exception as e:
            logging.error(f"Error closing database connection: {e}")
    
    async def close_all(self):
        """Close all connections in the pool"""
        async with self._lock:
            # Close active connections
            for connection in list(self._active_connections):
                await self._close_connection(connection)
            
            # Close idle connections
            while not self._pool.empty():
                try:
                    connection = self._pool.get_nowait()
                    await self._close_connection(connection)
                except asyncio.QueueEmpty:
                    break
            
            # Close engine
            if self._engine:
                await self._engine.dispose()
                
            self._initialized = False
            logging.info("Database connection pool closed")
    
    def get_stats(self) -> PoolStats:
        """Get current pool statistics"""
        return PoolStats(
            total_connections=self.stats.total_connections,
            active_connections=self.stats.active_connections,
            idle_connections=self.stats.idle_connections,
            waiting_requests=self.stats.waiting_requests,
            total_created=self.stats.total_created,
            total_closed=self.stats.total_closed,
            peak_connections=self.stats.peak_connections
        )

class DatabaseManager:
    """High-level database management with pooling"""
    
    def __init__(self, database_url: str = "sqlite+aiosqlite:///./emobot.db"):
        self.database_url = database_url
        self.pool = AsyncConnectionPool(database_url)
        self._initialized = False
    
    async def initialize(self):
        """Initialize database manager"""
        if self._initialized:
            return
            
        await self.pool.initialize()
        
        # Run database migrations if needed
        await self._run_migrations()
        
        self._initialized = True
        logging.info("Database manager initialized")
    
    async def _run_migrations(self):
        """Run database migrations"""
        async with self.pool.get_connection() as session:
            # Create tables if they don't exist
            await session.execute(text("""
                CREATE TABLE IF NOT EXISTS episodic_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    emotion_vector TEXT NOT NULL,
                    event_text TEXT NOT NULL,
                    intensity REAL,
                    user_id TEXT,
                    created_at REAL DEFAULT (strftime('%s', 'now'))
                )
            """))
            
            await session.execute(text("""
                CREATE TABLE IF NOT EXISTS long_term_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    user_id TEXT,
                    created_at REAL DEFAULT (strftime('%s', 'now')),
                    updated_at REAL DEFAULT (strftime('%s', 'now'))
                )
            """))
            
            await session.execute(text("""
                CREATE TABLE IF NOT EXISTS developmental_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    environment_type TEXT NOT NULL,
                    personality_traits TEXT NOT NULL,
                    attachment_bonds TEXT NOT NULL,
                    traumas TEXT NOT NULL,
                    created_at REAL DEFAULT (strftime('%s', 'now')),
                    updated_at REAL DEFAULT (strftime('%s', 'now'))
                )
            """))
            
            await session.commit()
            logging.info("Database migrations completed")
    
    @asynccontextmanager
    async def get_session(self):
        """Get a database session from the pool"""
        async with self.pool.get_connection() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
    
    async def execute_query(self, query: str, params: tuple = None):
        """Execute a database query"""
        async with self.get_session() as session:
            result = await session.execute(text(query), params or ())
            return result.fetchall()
    
    async def execute_scalar(self, query: str, params: tuple = None):
        """Execute a query and return a single value"""
        async with self.get_session() as session:
            result = await session.execute(text(query), params or ())
            row = result.first()
            return row[0] if row else None
    
    def get_pool_stats(self) -> PoolStats:
        """Get connection pool statistics"""
        return self.pool.get_stats()
    
    async def cleanup(self):
        """Cleanup database resources"""
        await self.pool.close_all()
        self._initialized = False

# Global database manager instance
database_manager = DatabaseManager()

# Decorator for database operations
@asynccontextmanager
async def database_session():
    """Context manager for database sessions"""
    async with database_manager.get_session() as session:
        yield session

# Health check for database
async def check_database_health() -> Dict[str, Any]:
    """Check database health status"""
    try:
        stats = database_manager.get_pool_stats()
        
        # Test database connectivity
        start_time = time.time()
        await database_manager.execute_query("SELECT 1")
        response_time = time.time() - start_time
        
        return {
            "status": "healthy",
            "response_time_ms": response_time * 1000,
            "pool_stats": {
                "total_connections": stats.total_connections,
                "active_connections": stats.active_connections,
                "idle_connections": stats.idle_connections,
                "waiting_requests": stats.waiting_requests,
                "peak_connections": stats.peak_connections
            },
            "timestamp": time.time()
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": time.time()
        }

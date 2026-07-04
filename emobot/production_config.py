"""
Production Configuration for Emobot
Enterprise-ready configuration with monitoring, scaling, and security
"""

import os
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

class Environment(Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"

@dataclass
class ProductionConfig:
    """Production-ready configuration for Emobot"""
    
    # Environment
    environment: Environment = Environment.PRODUCTION
    
    # Performance Settings
    max_concurrent_users: int = 1000
    connection_pool_size: int = 20
    memory_limit_mb: int = 1024
    cpu_limit_percent: float = 80.0
    
    # Security Settings
    enable_rate_limiting: bool = True
    max_requests_per_minute: int = 100
    enable_ip_blocking: bool = True
    session_timeout_minutes: int = 30
    
    # Monitoring Settings
    enable_health_checks: bool = True
    health_check_interval_seconds: int = 30
    enable_performance_monitoring: bool = True
    enable_error_tracking: bool = True
    
    # Database Settings
    database_connection_timeout: int = 30
    database_pool_timeout: int = 3600
    enable_database_ssl: bool = True
    
    # WebSocket Settings
    websocket_max_queue_size: int = 10000
    websocket_processing_workers: int = 8
    websocket_message_timeout: int = 30
    enable_websocket_compression: bool = True
    
    # Developmental Settings
    enable_developmental_learning: bool = True
    developmental_learning_rate: float = 0.1
    memory_consolidation_interval: int = 3600
    trauma_decay_rate: float = 0.95
    enable_sleep_cycles: bool = True
    
    # Logging Settings
    log_level: str = "INFO"
    enable_structured_logging: bool = True
    log_retention_days: int = 30
    enable_audit_logging: bool = True
    
    # Security Settings (Advanced)
    enable_input_sanitization: bool = True
    enable_sql_injection_protection: bool = True
    enable_xss_protection: bool = True
    enable_command_injection_protection: bool = True
    enable_csrf_protection: bool = True
    
    # Caching Settings
    enable_redis_caching: bool = True
    cache_ttl_seconds: int = 300
    enable_response_caching: bool = True
    
    # Load Balancing Settings
    enable_load_balancing: bool = True
    load_balancer_algorithm: str = "round_robin"
    enable_health_checks: bool = True
    
    # Backup Settings
    enable_automatic_backups: bool = True
    backup_interval_hours: int = 24
    backup_retention_days: int = 30
    enable_database_backups: bool = True
    
    @classmethod
    def from_environment(cls) -> 'ProductionConfig':
        """Load configuration from environment variables"""
        return cls(
            environment=Environment(os.getenv('EMOTION_ENVIRONMENT', 'production')),
            max_concurrent_users=int(os.getenv('EMOTION_MAX_CONCURRENT_USERS', '1000')),
            connection_pool_size=int(os.getenv('EMOTION_CONNECTION_POOL_SIZE', '20')),
            memory_limit_mb=int(os.getenv('EMOTION_MEMORY_LIMIT_MB', '1024')),
            cpu_limit_percent=float(os.getenv('EMOTION_CPU_LIMIT_PERCENT', '80.0')),
            enable_rate_limiting=os.getenv('EMOTION_ENABLE_RATE_LIMITING', 'true').lower() == 'true',
            max_requests_per_minute=int(os.getenv('EMOTION_MAX_REQUESTS_PER_MINUTE', '100')),
            enable_ip_blocking=os.getenv('EMOTION_ENABLE_IP_BLOCKING', 'true').lower() == 'true',
            session_timeout_minutes=int(os.getenv('EMOTION_SESSION_TIMEOUT_MINUTES', '30')),
            enable_health_checks=os.getenv('EMOTION_ENABLE_HEALTH_CHECKS', 'true').lower() == 'true',
            health_check_interval_seconds=int(os.getenv('EMOTION_HEALTH_CHECK_INTERVAL_SECONDS', '30')),
            enable_performance_monitoring=os.getenv('EMOTION_ENABLE_PERFORMANCE_MONITORING', 'true').lower() == 'true',
            enable_error_tracking=os.getenv('EMOTION_ENABLE_ERROR_TRACKING', 'true').lower() == 'true',
            database_connection_timeout=int(os.getenv('EMOTION_DATABASE_CONNECTION_TIMEOUT', '30')),
            database_pool_timeout=int(os.getenv('EMOTION_DATABASE_POOL_TIMEOUT', '3600')),
            enable_database_ssl=os.getenv('EMOTION_ENABLE_DATABASE_SSL', 'true').lower() == 'true',
            websocket_max_queue_size=int(os.getenv('EMOTION_WEBSOCKET_MAX_QUEUE_SIZE', '10000')),
            websocket_processing_workers=int(os.getenv('EMOTION_WEBSOCKET_PROCESSING_WORKERS', '8')),
            websocket_message_timeout=int(os.getenv('EMOTION_WEBSOCKET_MESSAGE_TIMEOUT', '30')),
            enable_websocket_compression=os.getenv('EMOTION_ENABLE_WEBSOCKET_COMPRESSION', 'true').lower() == 'true',
            enable_developmental_learning=os.getenv('EMOTION_ENABLE_DEVELOPMENTAL_LEARNING', 'true').lower() == 'true',
            developmental_learning_rate=float(os.getenv('EMOTION_DEVELOPMENTAL_LEARNING_RATE', '0.1')),
            memory_consolidation_interval=int(os.getenv('EMOTION_MEMORY_CONSOLIDATION_INTERVAL', '3600')),
            trauma_decay_rate=float(os.getenv('EMOTION_TRAUMA_DECAY_RATE', '0.95')),
            enable_sleep_cycles=os.getenv('EMOTION_ENABLE_SLEEP_CYCLES', 'true').lower() == 'true'),
            log_level=os.getenv('EMOTION_LOG_LEVEL', 'INFO'),
            enable_structured_logging=os.getenv('EMOTION_ENABLE_STRUCTURED_LOGGING', 'true').lower() == 'true',
            log_retention_days=int(os.getenv('EMOTION_LOG_RETENTION_DAYS', '30')),
            enable_audit_logging=os.getenv('EMOTION_ENABLE_AUDIT_LOGGING', 'true').lower() == 'true',
            enable_input_sanitization=os.getenv('EMOTION_ENABLE_INPUT_SANITIZATION', 'true').lower() == 'true',
            enable_sql_injection_protection=os.getenv('EMOTION_ENABLE_SQL_INJECTION_PROTECTION', 'true').lower() == 'true',
            enable_xss_protection=os.getenv('EMOTION_ENABLE_XSS_PROTECTION', 'true').lower() == 'true',
            enable_command_injection_protection=os.getenv('EMOTION_ENABLE_COMMAND_INJECTION_PROTECTION', 'true').lower() == 'true',
            enable_csrf_protection=os.getenv('EMOTION_ENABLE_CSRF_PROTECTION', 'true').lower() == 'true',
            enable_redis_caching=os.getenv('EMOTION_ENABLE_REDIS_CACHING', 'true').lower() == 'true',
            cache_ttl_seconds=int(os.getenv('EMOTION_CACHE_TTL_SECONDS', '300')),
            enable_response_caching=os.getenv('EMOTION_ENABLE_RESPONSE_CACHING', 'true').lower() == 'true',
            enable_load_balancing=os.getenv('EMOTION_ENABLE_LOAD_BALANCING', 'true').lower() == 'true',
            load_balancer_algorithm=os.getenv('EMOTION_LOAD_BALANCER_ALGORITHM', 'round_robin'),
            enable_health_checks=os.getenv('EMOTION_ENABLE_HEALTH_CHECKS', 'true').lower() == 'true',
            enable_automatic_backups=os.getenv('EMOTION_ENABLE_AUTOMATIC_BACKUPS', 'true').lower() == 'true',
            backup_interval_hours=int(os.getenv('EMOTION_BACKUP_INTERVAL_HOURS', '24')),
            backup_retention_days=int(os.getenv('EMOTION_BACKUP_RETENTION_DAYS', '30')),
            enable_database_backups=os.getenv('EMOTION_ENABLE_DATABASE_BACKUPS', 'true').lower() == 'true')
        )
    
    def validate(self) -> Dict[str, Any]:
        """Validate configuration settings"""
        errors = []
        
        if self.max_concurrent_users <= 0:
            errors.append("max_concurrent_users must be greater than 0")
        
        if self.connection_pool_size <= 0:
            errors.append("connection_pool_size must be greater than 0")
        
        if self.memory_limit_mb <= 0:
            errors.append("memory_limit_mb must be greater than 0")
        
        if self.cpu_limit_percent <= 0 or self.cpu_limit_percent > 100:
            errors.append("cpu_limit_percent must be between 0 and 100")
        
        if self.max_requests_per_minute <= 0:
            errors.append("max_requests_per_minute must be greater than 0")
        
        if self.session_timeout_minutes <= 0:
            errors.append("session_timeout_minutes must be greater than 0")
        
        if self.health_check_interval_seconds <= 0:
            errors.append("health_check_interval_seconds must be greater than 0")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "environment": self.environment.value
        }
    
    def get_database_url(self) -> str:
        """Get appropriate database URL based on environment"""
        if self.environment == Environment.PRODUCTION:
            return os.getenv('EMOTION_DATABASE_URL', 'postgresql://emobot:emobot_password@postgres:5432/emobot')
        elif self.environment == Environment.STAGING:
            return os.getenv('EMOTION_DATABASE_URL', 'postgresql://emobot:staging_password@postgres:5432/emobot_staging')
        else:
            return os.getenv('EMOTION_DATABASE_URL', 'sqlite+aiosqlite:///./data/emobot.db')
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration"""
        return {
            "level": self.log_level,
            "structured": self.enable_structured_logging,
            "retention_days": self.log_retention_days,
            "audit": self.enable_audit_logging
        }
    
    def get_redis_config(self) -> Dict[str, Any]:
        """Get Redis configuration"""
        return {
            "enabled": self.enable_redis_caching,
            "ttl_seconds": self.cache_ttl_seconds,
            "host": os.getenv('EMOTION_REDIS_HOST', 'localhost'),
            "port": int(os.getenv('EMOTION_REDIS_PORT', '6379')),
            "password": os.getenv('EMOTION_REDIS_PASSWORD', ''),
            "db": int(os.getenv('EMOTION_REDIS_DB', '0'))
        }
    
    def get_monitoring_config(self) -> Dict[str, Any]:
        """Get monitoring configuration"""
        return {
            "health_checks": {
                "enabled": self.enable_health_checks,
                "interval_seconds": self.health_check_interval_seconds
            },
            "performance": {
                "enabled": self.enable_performance_monitoring,
                "memory_limit_mb": self.memory_limit_mb,
                "cpu_limit_percent": self.cpu_limit_percent
            },
            "errors": {
                "enabled": self.enable_error_tracking,
                "retention_days": self.log_retention_days
            }
        }
    
    def get_developmental_config(self) -> Dict[str, Any]:
        """Get developmental system configuration"""
        return {
            "enabled": self.enable_developmental_learning,
            "learning_rate": self.developmental_learning_rate,
            "memory_consolidation": {
                "enabled": self.enable_sleep_cycles,
                "interval_seconds": self.memory_consolidation_interval,
                "trauma_decay_rate": self.trauma_decay_rate
            }
        }
    
    def get_security_config(self) -> Dict[str, Any]:
        """Get security configuration"""
        return {
            "input_validation": {
                "enabled": self.enable_input_sanitization,
                "sql_injection": self.enable_sql_injection_protection,
                "xss": self.enable_xss_protection,
                "command_injection": self.enable_command_injection_protection,
                "csrf": self.enable_csrf_protection
            },
            "rate_limiting": {
                "enabled": self.enable_rate_limiting,
                "max_requests_per_minute": self.max_requests_per_minute,
                "session_timeout_minutes": self.session_timeout_minutes
            },
            "ip_blocking": {
                "enabled": self.enable_ip_blocking,
                "automatic": True
            }
        }
    
    def get_websocket_config(self) -> Dict[str, Any]:
        """Get WebSocket configuration"""
        return {
            "max_queue_size": self.websocket_max_queue_size,
            "processing_workers": self.websocket_processing_workers,
            "message_timeout": self.websocket_message_timeout,
            "compression": self.enable_websocket_compression
        }
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        return {
            "url": self.get_database_url(),
            "pool_size": self.connection_pool_size,
            "connection_timeout": self.database_connection_timeout,
            "pool_timeout": self.database_pool_timeout,
            "ssl_enabled": self.enable_database_ssl
        }
    
    def get_performance_config(self) -> Dict[str, Any]:
        """Get performance configuration"""
        return {
            "max_concurrent_users": self.max_concurrent_users,
            "memory_limit_mb": self.memory_limit_mb,
            "cpu_limit_percent": self.cpu_limit_percent,
            "connection_pool_size": self.connection_pool_size
        }
    
    def get_backup_config(self) -> Dict[str, Any]:
        """Get backup configuration"""
        return {
            "enabled": self.enable_automatic_backups,
            "interval_hours": self.backup_interval_hours,
            "retention_days": self.backup_retention_days,
            "database": self.enable_database_backups
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            "environment": self.environment.value,
            "performance": self.get_performance_config(),
            "security": self.get_security_config(),
            "database": self.get_database_config(),
            "websocket": self.get_websocket_config(),
            "monitoring": self.get_monitoring_config(),
            "developmental": self.get_developmental_config(),
            "logging": self.get_logging_config(),
            "backup": self.get_backup_config()
        }

# Global production configuration
production_config = ProductionConfig.from_environment()

def get_production_config() -> ProductionConfig:
    """Get global production configuration"""
    return production_config

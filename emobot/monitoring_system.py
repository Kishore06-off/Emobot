import asyncio
import time
import json
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
from enum import Enum
from collections import deque
from emobot.logger import logger
from session_manager import session_manager
from circuit_breaker import circuit_breaker_registry
from error_handler import global_error_handler
from emobot.config_validator import config_validator

class AlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class MetricType(Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"

@dataclass
class Metric:
    name: str
    value: float
    metric_type: MetricType
    timestamp: float
    labels: Dict[str, str] = None
    unit: str = ""

@dataclass
class Alert:
    name: str
    level: AlertLevel
    message: str
    timestamp: float
    source: str
    metadata: Dict[str, Any] = None
    resolved: bool = False
    resolved_at: Optional[float] = None

@dataclass
class HealthCheck:
    name: str
    status: str
    message: str
    timestamp: float
    response_time: float
    metadata: Dict[str, Any] = None

class MonitoringSystem:
    """Comprehensive monitoring and alerting system"""
    
    def __init__(self):
        self.metrics: Dict[str, deque] = {}  # name -> deque of metrics
        self.alerts: List[Alert] = []
        self.health_checks: Dict[str, HealthCheck] = {}
        self.alert_handlers: Dict[AlertLevel, List[Callable]] = {
            level: [] for level in AlertLevel
        }
        self.metric_handlers: List[Callable] = []
        self.max_metrics_history = 1000
        self.max_alerts_history = 500
        self.monitoring_interval = 30  # seconds
        self._monitoring_task = None
        self._running = False
        
        # Initialize default metrics
        self._setup_default_metrics()
    
    def _setup_default_metrics(self):
        """Setup default system metrics"""
        self.register_metric("active_sessions", MetricType.GAUGE, "count")
        self.register_metric("total_requests", MetricType.COUNTER, "requests")
        self.register_metric("request_duration", MetricType.HISTOGRAM, "seconds")
        self.register_metric("error_rate", MetricType.GAUGE, "percentage")
        self.register_metric("memory_usage", MetricType.GAUGE, "bytes")
        self.register_metric("cpu_usage", MetricType.GAUGE, "percentage")
    
    def register_metric(self, name: str, metric_type: MetricType, unit: str = ""):
        """Register a new metric"""
        if name not in self.metrics:
            self.metrics[name] = deque(maxlen=self.max_metrics_history)
        logger.debug(f"Registered metric: {name} ({metric_type.value})")
    
    def record_metric(self, name: str, value: float, labels: Dict[str, str] = None):
        """Record a metric value"""
        if name not in self.metrics:
            self.register_metric(name, MetricType.GAUGE)
        
        metric = Metric(
            name=name,
            value=value,
            metric_type=MetricType.GAUGE,
            timestamp=time.time(),
            labels=labels or {},
            unit=""
        )
        
        self.metrics[name].append(metric)
        
        # Notify handlers
        for handler in self.metric_handlers:
            try:
                handler(metric)
            except Exception as e:
                logger.error(f"Metric handler failed: {e}")
    
    def increment_counter(self, name: str, value: float = 1.0, labels: Dict[str, str] = None):
        """Increment a counter metric"""
        if name not in self.metrics:
            self.register_metric(name, MetricType.COUNTER)
        
        # Get current value or start at 0
        current_value = 0.0
        if self.metrics[name]:
            current_value = self.metrics[name][-1].value
        
        new_value = current_value + value
        self.record_metric(name, new_value, labels)
    
    def set_gauge(self, name: str, value: float, labels: Dict[str, str] = None):
        """Set a gauge metric value"""
        self.record_metric(name, value, labels)
    
    def record_timer(self, name: str, duration: float, labels: Dict[str, str] = None):
        """Record a timer metric"""
        self.record_metric(name, duration, labels)
    
    def create_alert(self, name: str, level: AlertLevel, message: str, 
                    source: str = "system", metadata: Dict[str, Any] = None):
        """Create an alert"""
        alert = Alert(
            name=name,
            level=level,
            message=message,
            timestamp=time.time(),
            source=source,
            metadata=metadata or {}
        )
        
        self.alerts.append(alert)
        
        # Limit alert history
        if len(self.alerts) > self.max_alerts_history:
            self.alerts.pop(0)
        
        # Notify alert handlers
        handlers = self.alert_handlers[level]
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    asyncio.create_task(handler(alert))
                else:
                    handler(alert)
            except Exception as e:
                logger.error(f"Alert handler failed: {e}")
        
        logger.warning(f"Alert created: [{level.value.upper()}] {name} - {message}")
    
    def resolve_alert(self, name: str, resolution_message: str = ""):
        """Resolve an alert"""
        for alert in self.alerts:
            if alert.name == name and not alert.resolved:
                alert.resolved = True
                alert.resolved_at = time.time()
                logger.info(f"Alert resolved: {name}")
                if resolution_message:
                    logger.info(f"Resolution: {resolution_message}")
                break
    
    def register_alert_handler(self, level: AlertLevel, handler: Callable):
        """Register an alert handler"""
        self.alert_handlers[level].append(handler)
        logger.debug(f"Registered alert handler for {level.value}")
    
    def register_metric_handler(self, handler: Callable):
        """Register a metric handler"""
        self.metric_handlers.append(handler)
        logger.debug("Registered metric handler")
    
    async def run_health_checks(self):
        """Run all health checks"""
        health_checks = []
        
        # Session manager health
        try:
            active_sessions = session_manager.get_active_session_count()
            health_checks.append(HealthCheck(
                name="session_manager",
                status="healthy",
                message=f"{active_sessions} active sessions",
                timestamp=time.time(),
                response_time=0.0,
                metadata={"active_sessions": active_sessions}
            ))
        except Exception as e:
            health_checks.append(HealthCheck(
                name="session_manager",
                status="unhealthy",
                message=str(e),
                timestamp=time.time(),
                response_time=0.0
            ))
        
        # Circuit breaker health
        try:
            cb_status = circuit_breaker_registry.get_all_status()
            open_circuits = [name for name, status in cb_status.items() if status["state"] == "open"]
            
            if open_circuits:
                health_checks.append(HealthCheck(
                    name="circuit_breakers",
                    status="degraded",
                    message=f"Open circuits: {open_circuits}",
                    timestamp=time.time(),
                    response_time=0.0,
                    metadata={"open_circuits": open_circuits}
                ))
            else:
                health_checks.append(HealthCheck(
                    name="circuit_breakers",
                    status="healthy",
                    message="All circuits closed",
                    timestamp=time.time(),
                    response_time=0.0
                ))
        except Exception as e:
            health_checks.append(HealthCheck(
                name="circuit_breakers",
                status="unhealthy",
                message=str(e),
                timestamp=time.time(),
                response_time=0.0
            ))
        
        # Error rate health
        try:
            error_stats = global_error_handler.get_error_statistics()
            total_errors = error_stats["total_errors"]
            
            if total_errors > 100:  # Threshold for error alert
                health_checks.append(HealthCheck(
                    name="error_rate",
                    status="degraded",
                    message=f"High error rate: {total_errors} errors",
                    timestamp=time.time(),
                    response_time=0.0,
                    metadata=error_stats
                ))
            else:
                health_checks.append(HealthCheck(
                    name="error_rate",
                    status="healthy",
                    message=f"Normal error rate: {total_errors} errors",
                    timestamp=time.time(),
                    response_time=0.0
                ))
        except Exception as e:
            health_checks.append(HealthCheck(
                name="error_rate",
                status="unhealthy",
                message=str(e),
                timestamp=time.time(),
                response_time=0.0
            ))
        
        # Memory usage health
        try:
            import psutil
            memory_info = psutil.virtual_memory()
            memory_percent = memory_info.percent
            
            if memory_percent > 90:
                health_checks.append(HealthCheck(
                    name="memory_usage",
                    status="critical",
                    message=f"High memory usage: {memory_percent:.1f}%",
                    timestamp=time.time(),
                    response_time=0.0,
                    metadata={"memory_percent": memory_percent, "available_mb": memory_info.available // 1024 // 1024}
                ))
            elif memory_percent > 80:
                health_checks.append(HealthCheck(
                    name="memory_usage",
                    status="degraded",
                    message=f"Elevated memory usage: {memory_percent:.1f}%",
                    timestamp=time.time(),
                    response_time=0.0,
                    metadata={"memory_percent": memory_percent}
                ))
            else:
                health_checks.append(HealthCheck(
                    name="memory_usage",
                    status="healthy",
                    message=f"Normal memory usage: {memory_percent:.1f}%",
                    timestamp=time.time(),
                    response_time=0.0,
                    metadata={"memory_percent": memory_percent}
                ))
        except ImportError:
            # psutil not available
            health_checks.append(HealthCheck(
                name="memory_usage",
                status="unknown",
                message="psutil not available for memory monitoring",
                timestamp=time.time(),
                response_time=0.0
            ))
        except Exception as e:
            health_checks.append(HealthCheck(
                name="memory_usage",
                status="unhealthy",
                message=str(e),
                timestamp=time.time(),
                response_time=0.0
            ))
        
        # Store health checks
        for check in health_checks:
            self.health_checks[check.name] = check
        
        return health_checks
    
    async def monitoring_loop(self):
        """Main monitoring loop"""
        while self._running:
            try:
                # Update system metrics
                await self._update_system_metrics()
                
                # Run health checks
                health_checks = await self.run_health_checks()
                
                # Check for alerts
                await self._check_alert_conditions(health_checks)
                
                # Wait for next iteration
                await asyncio.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(5)  # Short delay before retry
    
    async def _update_system_metrics(self):
        """Update system metrics"""
        try:
            # Update session metrics
            active_sessions = session_manager.get_active_session_count()
            self.set_gauge("active_sessions", active_sessions)
            
            # Update error metrics
            error_stats = global_error_handler.get_error_statistics()
            self.set_gauge("error_rate", error_stats["total_errors"])
            
            # Update memory metrics if psutil is available
            try:
                import psutil
                memory_info = psutil.virtual_memory()
                self.set_gauge("memory_usage", memory_info.used)
                self.set_gauge("memory_percent", memory_info.percent)
                
                cpu_percent = psutil.cpu_percent()
                self.set_gauge("cpu_usage", cpu_percent)
            except ImportError:
                pass  # psutil not available
                
        except Exception as e:
            logger.error(f"Error updating system metrics: {e}")
    
    async def _check_alert_conditions(self, health_checks: List[HealthCheck]):
        """Check for alert conditions"""
        for check in health_checks:
            if check.status == "critical":
                self.create_alert(
                    name=f"{check.name}_critical",
                    level=AlertLevel.CRITICAL,
                    message=check.message,
                    source="health_check",
                    metadata=asdict(check)
                )
            elif check.status == "unhealthy":
                self.create_alert(
                    name=f"{check.name}_unhealthy",
                    level=AlertLevel.ERROR,
                    message=check.message,
                    source="health_check",
                    metadata=asdict(check)
                )
            elif check.status == "degraded":
                self.create_alert(
                    name=f"{check.name}_degraded",
                    level=AlertLevel.WARNING,
                    message=check.message,
                    source="health_check",
                    metadata=asdict(check)
                )
    
    async def start_monitoring(self):
        """Start the monitoring system"""
        if self._running:
            logger.warning("Monitoring is already running")
            return
        
        self._running = True
        self._monitoring_task = asyncio.create_task(self.monitoring_loop())
        logger.info("Monitoring system started")
    
    async def stop_monitoring(self):
        """Stop the monitoring system"""
        if not self._running:
            return
        
        self._running = False
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Monitoring system stopped")
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get metrics summary"""
        summary = {}
        for name, metric_deque in self.metrics.items():
            if metric_deque:
                latest = metric_deque[-1]
                summary[name] = {
                    "latest_value": latest.value,
                    "timestamp": latest.timestamp,
                    "count": len(metric_deque)
                }
        return summary
    
    def get_alerts_summary(self) -> Dict[str, Any]:
        """Get alerts summary"""
        total_alerts = len(self.alerts)
        active_alerts = len([a for a in self.alerts if not a.resolved])
        
        by_level = {}
        for level in AlertLevel:
            by_level[level.value] = len([a for a in self.alerts if a.level == level])
        
        return {
            "total_alerts": total_alerts,
            "active_alerts": active_alerts,
            "by_level": by_level,
            "recent_alerts": [
                {
                    "name": a.name,
                    "level": a.level.value,
                    "message": a.message,
                    "timestamp": a.timestamp,
                    "resolved": a.resolved
                }
                for a in self.alerts[-10:]  # Last 10 alerts
            ]
        }
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get overall health status"""
        if not self.health_checks:
            return {"status": "unknown", "checks": []}
        
        checks = list(self.health_checks.values())
        status_counts = {}
        for check in checks:
            status_counts[check.status] = status_counts.get(check.status, 0) + 1
        
        # Determine overall status
        if status_counts.get("critical", 0) > 0:
            overall_status = "critical"
        elif status_counts.get("unhealthy", 0) > 0:
            overall_status = "unhealthy"
        elif status_counts.get("degraded", 0) > 0:
            overall_status = "degraded"
        else:
            overall_status = "healthy"
        
        return {
            "status": overall_status,
            "status_counts": status_counts,
            "checks": [
                {
                    "name": check.name,
                    "status": check.status,
                    "message": check.message,
                    "timestamp": check.timestamp,
                    "response_time": check.response_time
                }
                for check in checks
            ]
        }

# Global monitoring system
monitoring_system = MonitoringSystem()

# Default alert handlers
async def console_alert_handler(alert: Alert):
    """Console alert handler"""
    level_emoji = {
        AlertLevel.INFO: "ℹ️",
        AlertLevel.WARNING: "⚠️",
        AlertLevel.ERROR: "❌",
        AlertLevel.CRITICAL: "🚨"
    }
    
    emoji = level_emoji.get(alert.level, "📋")
    print(f"{emoji} [{alert.level.value.upper()}] {alert.name}: {alert.message}")

def register_default_alert_handlers():
    """Register default alert handlers"""
    monitoring_system.register_alert_handler(AlertLevel.WARNING, console_alert_handler)
    monitoring_system.register_alert_handler(AlertLevel.ERROR, console_alert_handler)
    monitoring_system.register_alert_handler(AlertLevel.CRITICAL, console_alert_handler)

# Initialize default handlers
register_default_alert_handlers()

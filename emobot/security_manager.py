import hashlib
import hmac
import secrets
import time
import ipaddress
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict, deque
from emobot.logger import logger
from monitoring_system import monitoring_system, AlertLevel

class SecurityLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ThreatType(Enum):
    BRUTE_FORCE = "brute_force"
    RATE_LIMIT = "rate_limit"
    INJECTION = "injection"
    XSS = "xss"
    CSRF = "csrf"
    SUSPICIOUS_IP = "suspicious_ip"
    ANOMALOUS_BEHAVIOR = "anomalous_behavior"

@dataclass
class SecurityEvent:
    event_type: ThreatType
    source_ip: str
    timestamp: float
    severity: SecurityLevel
    description: str
    metadata: Dict[str, any] = None

@dataclass
class SecurityPolicy:
    max_login_attempts: int = 5
    login_window: int = 300  # 5 minutes
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # 1 minute
    suspicious_ip_threshold: int = 10
    block_duration: int = 3600  # 1 hour
    session_timeout: int = 3600  # 1 hour

class SecurityManager:
    """Comprehensive security management system"""
    
    def __init__(self, policy: Optional[SecurityPolicy] = None):
        self.policy = policy or SecurityPolicy()
        self.security_events: deque = deque(maxlen=1000)
        self.blocked_ips: Dict[str, float] = {}  # ip -> unblock_time
        self.failed_attempts: Dict[str, List[float]] = defaultdict(list)
        self.rate_limits: Dict[str, List[float]] = defaultdict(list)
        self.active_sessions: Dict[str, float] = {}  # session_id -> last_activity
        self.security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
        }
        
        # Load suspicious IP patterns
        self.suspicious_patterns = self._load_suspicious_patterns()
        
        # Start background cleanup task
        self._cleanup_task = None
        self._running = False
    
    def _load_suspicious_patterns(self) -> Set[str]:
        """Load suspicious IP patterns and ranges"""
        patterns = set()
        
        # Common proxy/VPN ranges (example)
        suspicious_ranges = [
            "10.0.0.0/8",     # Private network
            "172.16.0.0/12",  # Private network
            "192.168.0.0/16", # Private network
            "127.0.0.0/8",    # Loopback
        ]
        
        for range_str in suspicious_ranges:
            try:
                network = ipaddress.ip_network(range_str, strict=False)
                patterns.add(str(network))
            except:
                continue
        
        return patterns
    
    def is_ip_blocked(self, ip: str) -> bool:
        """Check if IP is blocked"""
        # Check explicit blocks
        if ip in self.blocked_ips:
            if time.time() < self.blocked_ips[ip]:
                return True
            else:
                # Block expired, remove it
                del self.blocked_ips[ip]
        
        # Check suspicious patterns
        try:
            ip_obj = ipaddress.ip_address(ip)
            for pattern in self.suspicious_patterns:
                try:
                    network = ipaddress.ip_network(pattern, strict=False)
                    if ip_obj in network:
                        return True
                except:
                    continue
        except:
            pass
        
        return False
    
    def block_ip(self, ip: str, duration: Optional[int] = None, reason: str = "Security violation"):
        """Block an IP address"""
        duration = duration or self.policy.block_duration
        unblock_time = time.time() + duration
        
        self.blocked_ips[ip] = unblock_time
        
        # Log security event
        self._log_security_event(
            ThreatType.SUSPICIOUS_IP,
            ip,
            SecurityLevel.HIGH,
            f"IP blocked: {reason}",
            {"duration": duration, "unblock_time": unblock_time}
        )
        
        # Create alert
        monitoring_system.create_alert(
            name="ip_blocked",
            level=AlertLevel.WARNING,
            message=f"IP {ip} blocked for {duration}s: {reason}",
            source="security_manager",
            metadata={"ip": ip, "duration": duration, "reason": reason}
        )
        
        logger.warning(f"IP {ip} blocked for {duration}s: {reason}")
    
    def check_rate_limit(self, ip: str, identifier: str = None) -> bool:
        """Check if request exceeds rate limit"""
        key = identifier or ip
        now = time.time()
        
        # Clean old requests
        self.rate_limits[key] = [
            req_time for req_time in self.rate_limits[key]
            if now - req_time < self.policy.rate_limit_window
        ]
        
        # Check if limit exceeded
        if len(self.rate_limits[key]) >= self.policy.rate_limit_requests:
            self._log_security_event(
                ThreatType.RATE_LIMIT,
                ip,
                SecurityLevel.MEDIUM,
                f"Rate limit exceeded: {len(self.rate_limits[key])} requests",
                {"requests": len(self.rate_limits[key]), "window": self.policy.rate_limit_window}
            )
            
            # Block IP temporarily if rate limiting is severe
            if len(self.rate_limits[key]) > self.policy.rate_limit_requests * 2:
                self.block_ip(ip, duration=300, reason="Excessive rate limiting")
            
            return False
        
        # Record this request
        self.rate_limits[key].append(now)
        return True
    
    def check_brute_force(self, ip: str, success: bool = False):
        """Check for brute force attacks"""
        now = time.time()
        
        if success:
            # Reset failed attempts on success
            if ip in self.failed_attempts:
                del self.failed_attempts[ip]
            return
        
        # Record failed attempt
        self.failed_attempts[ip].append(now)
        
        # Clean old attempts
        self.failed_attempts[ip] = [
            attempt_time for attempt_time in self.failed_attempts[ip]
            if now - attempt_time < self.policy.login_window
        ]
        
        # Check if threshold exceeded
        if len(self.failed_attempts[ip]) >= self.policy.max_login_attempts:
            self.block_ip(ip, reason="Brute force attack detected")
            
            self._log_security_event(
                ThreatType.BRUTE_FORCE,
                ip,
                SecurityLevel.HIGH,
                f"Brute force attack: {len(self.failed_attempts[ip])} failed attempts",
                {"attempts": len(self.failed_attempts[ip]), "window": self.policy.login_window}
            )
    
    def create_session(self, session_id: str, ip: str) -> bool:
        """Create a new session"""
        if self.is_ip_blocked(ip):
            return False
        
        self.active_sessions[session_id] = time.time()
        return True
    
    def validate_session(self, session_id: str, ip: str) -> bool:
        """Validate a session"""
        if session_id not in self.active_sessions:
            return False
        
        if self.is_ip_blocked(ip):
            return False
        
        # Update activity
        self.active_sessions[session_id] = time.time()
        return True
    
    def revoke_session(self, session_id: str):
        """Revoke a session"""
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
            logger.info(f"Session revoked: {session_id}")
    
    def get_security_headers(self) -> Dict[str, str]:
        """Get security headers for HTTP responses"""
        return self.security_headers.copy()
    
    def validate_input_security(self, input_data: str, context: str = "general") -> Tuple[bool, List[str]]:
        """Validate input for security threats"""
        threats = []
        
        # Check for injection patterns
        injection_patterns = [
            r"(?i)(union|select|insert|update|delete|drop|create|alter|exec|execute)\s",
            r"(?i)(<script|javascript:|vbscript:|data:)",
            r"(?i)(\.\.[\/\\])",
            r"(?i)(;|\||&|`|\$\(|\$\{)",
        ]
        
        import re
        for pattern in injection_patterns:
            if re.search(pattern, input_data):
                threats.append(f"Potential injection attack detected: {pattern}")
        
        # Check length limits
        if len(input_data) > 10000:
            threats.append("Input exceeds maximum allowed length")
        
        # Check for suspicious characters
        if any(char in input_data for char in ['\x00', '\r', '\n', '\t']):
            threats.append("Input contains suspicious control characters")
        
        is_valid = len(threats) == 0
        
        if not is_valid:
            self._log_security_event(
                ThreatType.INJECTION,
                "unknown",
                SecurityLevel.MEDIUM,
                f"Security threats detected in {context}",
                {"threats": threats, "input_length": len(input_data)}
            )
        
        return is_valid, threats
    
    def hash_password(self, password: str) -> str:
        """Hash a password securely"""
        salt = secrets.token_hex(32)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', 
                                      password.encode('utf-8'), 
                                      salt.encode('utf-8'), 
                                      100000)
        return f"{salt}${pwd_hash.hex()}"
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        try:
            salt, stored_hash = hashed_password.split('$')
            computed_hash = hashlib.pbkdf2_hmac('sha256',
                                           password.encode('utf-8'),
                                           salt.encode('utf-8'),
                                           100000)
            return hmac.compare_digest(computed_hash.hex(), stored_hash)
        except:
            return False
    
    def generate_secure_token(self, length: int = 32) -> str:
        """Generate a cryptographically secure token"""
        return secrets.token_urlsafe(length)
    
    def _log_security_event(self, event_type: ThreatType, source: str, 
                           severity: SecurityLevel, description: str, 
                           metadata: Dict[str, any] = None):
        """Log a security event"""
        event = SecurityEvent(
            event_type=event_type,
            source_ip=source,
            timestamp=time.time(),
            severity=severity,
            description=description,
            metadata=metadata or {}
        )
        
        self.security_events.append(event)
        
        # Log with appropriate level
        log_func = {
            SecurityLevel.LOW: logger.debug,
            SecurityLevel.MEDIUM: logger.warning,
            SecurityLevel.HIGH: logger.error,
            SecurityLevel.CRITICAL: logger.critical
        }.get(severity, logger.warning)
        
        log_func(f"[SECURITY] {event_type.value.upper()}: {description}")
    
    async def cleanup_expired_blocks(self):
        """Clean up expired IP blocks"""
        now = time.time()
        expired_ips = [ip for ip, unblock_time in self.blocked_ips.items() if now >= unblock_time]
        
        for ip in expired_ips:
            del self.blocked_ips[ip]
            logger.info(f"IP block expired: {ip}")
    
    async def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        now = time.time()
        expired_sessions = [
            session_id for session_id, last_activity in self.active_sessions.items()
            if now - last_activity > self.policy.session_timeout
        ]
        
        for session_id in expired_sessions:
            del self.active_sessions[session_id]
            logger.info(f"Session expired: {session_id}")
    
    async def security_maintenance_loop(self):
        """Background security maintenance loop"""
        while self._running:
            try:
                await self.cleanup_expired_blocks()
                await self.cleanup_expired_sessions()
                await asyncio.sleep(60)  # Run every minute
            except Exception as e:
                logger.error(f"Security maintenance error: {e}")
                await asyncio.sleep(10)
    
    async def start_security_monitoring(self):
        """Start security monitoring"""
        if self._running:
            return
        
        self._running = True
        self._cleanup_task = asyncio.create_task(self.security_maintenance_loop())
        logger.info("Security monitoring started")
    
    async def stop_security_monitoring(self):
        """Stop security monitoring"""
        if not self._running:
            return
        
        self._running = False
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Security monitoring stopped")
    
    def get_security_status(self) -> Dict[str, any]:
        """Get current security status"""
        return {
            "blocked_ips": len(self.blocked_ips),
            "active_sessions": len(self.active_sessions),
            "failed_attempts": {ip: len(attempts) for ip, attempts in self.failed_attempts.items()},
            "recent_events": [
                {
                    "type": event.event_type.value,
                    "source": event.source_ip,
                    "severity": event.severity.value,
                    "description": event.description,
                    "timestamp": event.timestamp
                }
                for event in list(self.security_events)[-10:]  # Last 10 events
            ]
        }

# Global security manager
security_manager = SecurityManager()

class SecurityMiddleware:
    """Middleware for security checks"""
    
    def __init__(self):
        self.security_manager = security_manager
    
    async def check_request_security(self, ip: str, user_agent: str = "", 
                                   session_id: str = None) -> Tuple[bool, Optional[str]]:
        """Check incoming request security"""
        # Check if IP is blocked
        if self.security_manager.is_ip_blocked(ip):
            return False, "IP address is blocked"
        
        # Check rate limiting
        if not self.security_manager.check_rate_limit(ip, session_id):
            return False, "Rate limit exceeded"
        
        # Validate session if provided
        if session_id and not self.security_manager.validate_session(session_id, ip):
            return False, "Invalid session"
        
        # Check for suspicious user agent
        suspicious_agents = ["sqlmap", "nikto", "nmap", "masscan"]
        if any(agent in user_agent.lower() for agent in suspicious_agents):
            self.security_manager.block_ip(ip, reason="Suspicious user agent")
            return False, "Suspicious user agent detected"
        
        return True, None

# Global security middleware
security_middleware = SecurityMiddleware()

"""
Enhanced Security Measures for Emobot
Provides comprehensive input validation, rate limiting, and threat detection
"""

import hashlib
import hmac
import secrets
import time
import re
from typing import Dict, List, Optional, Any, Callable
import ipaddress
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum, IntEnum
from collections import defaultdict, deque
import json

class ThreatLevel(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

class AttackType(Enum):
    SQL_INJECTION = "sql_injection"
    XSS = "xss"
    COMMAND_INJECTION = "command_injection"
    PATH_TRAVERSAL = "path_traversal"
    CSRF = "csrf"
    RATE_LIMIT = "rate_limit"
    BRUTE_FORCE = "brute_force"
    ANOMALOUS_BEHAVIOR = "anomalous_behavior"

@dataclass
class SecurityEvent:
    timestamp: float
    attack_type: AttackType
    threat_level: ThreatLevel
    source_ip: str
    user_agent: str
    payload: str
    blocked: bool
    reason: str

class EnhancedSecurityValidator:
    """Enhanced security validation system"""
    
    def __init__(self):
        self.security_events: deque = deque(maxlen=1000)
        self.blocked_ips: Dict[str, float] = {}  # ip -> unblock_time
        self.suspicious_patterns = self._load_suspicious_patterns()
        self.rate_limits: Dict[str, List[float]] = defaultdict(list)
        
        # Security thresholds
        self.max_input_length = 10000
        self.max_requests_per_minute = 60
        self.max_failed_attempts = 5
        self.block_duration = 3600  # 1 hour
        
        # Known malicious patterns
        self.malicious_patterns = {
            AttackType.SQL_INJECTION: [
                r"(?i)(union|select|insert|update|delete|drop|create|alter|exec|execute)\s",
                r"(?i)(\b(or|and)\s+\d+\s*=\s*\d+)",
                r"(?i)(\b(or|and)\s+['\"]?\w+['\"]?\s*=\s*['\"]?\w+['\"]?)",
                r"(?i)(--|#|\/\*|\*\/|;|')",
                r"(?i)(\b(xp_|sp_)\w+)",
                r"(?i)(\b(load_file|into\s+outfile)\b)"
            ],
            AttackType.XSS: [
                r"(?i)(<script[^>]*>.*?</script>)",
                r"(?i)(javascript:|vbscript:|data:)",
                r"(?i)(on\w+\s*=)",
                r"(?i)(<iframe[^>]*>)",
                r"(?i)(<object[^>]*>)",
                r"(?i)(<embed[^>]*>)",
                r"(?i)(<link[^>]*>)",
                r"(?i)(<meta[^>]*>)"
            ],
            AttackType.COMMAND_INJECTION: [
                r"(?i)(;|\||&|`|\$\(|\$\{)",
                r"(?i)(\b(nc|netcat|telnet|ssh|ftp|curl|wget)\b)",
                r"(?i)(\b(rm|mv|cp|cat|ls|ps|kill)\b)",
                r"(?i)(\b(python|perl|ruby|bash|sh|cmd|powershell)\b)"
            ],
            AttackType.PATH_TRAVERSAL: [
                r"(\.\.[\/\\])",
                r"(\/etc\/|\/bin\/|\/usr\/)",
                r"(\\windows\\system32\\)",
                r"(%2e%2e%2f|%2e%2e\\)",
                r"(\.\.\/|\.\.\\)"
            ]
        }
    
    def _load_suspicious_patterns(self) -> Set[str]:
        """Load suspicious patterns and ranges"""
        patterns = set()
        
        # Common proxy/VPN ranges
        suspicious_ranges = [
            "10.0.0.0/8",
            "172.16.0.0/12", 
            "192.168.0.0/16",
            "127.0.0.0/8"
        ]
        
        for range_str in suspicious_ranges:
            try:
                network = ipaddress.ip_network(range_str, strict=False)
                patterns.add(str(network))
            except:
                continue
        
        return patterns
    
    def validate_input(self, input_data: str, context: str = "general", 
                      source_ip: str = "", user_agent: str = "") -> Tuple[bool, List[str], ThreatLevel]:
        """Comprehensive input validation"""
        errors = []
        threat_level = ThreatLevel.LOW
        
        # Basic validation
        if not isinstance(input_data, str):
            errors.append("Input must be a string")
            return False, errors, ThreatLevel.HIGH
        
        # Length validation
        if len(input_data) > self.max_input_length:
            errors.append(f"Input exceeds maximum length of {self.max_input_length} characters")
            threat_level = max(threat_level, ThreatLevel.MEDIUM)
        
        # Check for suspicious patterns
        detected_attacks = self._detect_attack_patterns(input_data)
        if detected_attacks:
            for attack_type, patterns in detected_attacks.items():
                errors.append(f"Potential {attack_type.value} attack detected")
                threat_level = max(threat_level, ThreatLevel.HIGH if attack_type in [AttackType.SQL_INJECTION, AttackType.COMMAND_INJECTION] else ThreatLevel.MEDIUM)
        
        # Check for suspicious characters
        if self._has_suspicious_characters(input_data):
            errors.append("Input contains suspicious characters")
            threat_level = max(threat_level, ThreatLevel.MEDIUM)
        
        # Check for suspicious keywords
        suspicious_keywords = self._check_suspicious_keywords(input_data)
        if suspicious_keywords:
            errors.extend([f"Suspicious keyword: {keyword}" for keyword in suspicious_keywords])
            threat_level = max(threat_level, ThreatLevel.LOW)
        
        # Log security event if threats detected
        if threat_level > ThreatLevel.LOW:
            self._log_security_event(
                AttackType.ANOMALOUS_BEHAVIOR,
                threat_level,
                source_ip,
                user_agent,
                input_data[:100],  # Truncate for logging
                False,
                "; ".join(errors)
            )
        
        is_valid = len(errors) == 0 and threat_level != ThreatLevel.CRITICAL
        return is_valid, errors, threat_level
    
    def _detect_attack_patterns(self, input_data: str) -> Dict[AttackType, List[str]]:
        """Detect various attack patterns"""
        detected = defaultdict(list)
        
        for attack_type, patterns in self.malicious_patterns.items():
            for pattern in patterns:
                if re.search(pattern, input_data):
                    detected[attack_type].append(pattern)
                    break  # Only need one match per attack type
        
        return dict(detected)
    
    def _has_suspicious_characters(self, input_data: str) -> bool:
        """Check for suspicious characters"""
        suspicious_chars = ['\x00', '\r', '\n', '\t', '\x08', '\x0b', '\x0c']
        return any(char in input_data for char in suspicious_chars)
    
    def _check_suspicious_keywords(self, input_data: str) -> List[str]:
        """Check for suspicious keywords"""
        suspicious_keywords = [
            "password", "secret", "token", "key", "auth", "admin",
            "root", "system", "config", "database", "backup",
            "exploit", "payload", "shell", "reverse", "bind"
        ]
        
        input_lower = input_data.lower()
        found = [keyword for keyword in suspicious_keywords if keyword in input_lower]
        return found
    
    def check_rate_limit(self, identifier: str, window: int = 60) -> bool:
        """Check rate limiting"""
        now = time.time()
        
        # Clean old requests
        self.rate_limits[identifier] = [
            req_time for req_time in self.rate_limits[identifier]
            if now - req_time < window
        ]
        
        # Check if limit exceeded
        if len(self.rate_limits[identifier]) >= self.max_requests_per_minute:
            return False
        
        # Record this request
        self.rate_limits[identifier].append(now)
        return True
    
    def is_ip_blocked(self, ip: str) -> bool:
        """Check if IP is blocked"""
        # Check explicit blocks
        if ip in self.blocked_ips:
            if time.time() < self.blocked_ips[ip]:
                return True
            else:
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
        duration = duration or self.block_duration
        unblock_time = time.time() + duration
        
        self.blocked_ips[ip] = unblock_time
        
        self._log_security_event(
            AttackType.BRUTE_FORCE,
            ThreatLevel.HIGH,
            ip,
            "",
            "",
            True,
            f"IP blocked: {reason} (duration: {duration}s)"
        )
    
    def _log_security_event(self, attack_type: AttackType, threat_level: ThreatLevel,
                           source_ip: str, user_agent: str, payload: str, 
                           blocked: bool, reason: str):
        """Log security event"""
        event = SecurityEvent(
            timestamp=time.time(),
            attack_type=attack_type,
            threat_level=threat_level,
            source_ip=source_ip,
            user_agent=user_agent,
            payload=payload,
            blocked=blocked,
            reason=reason
        )
        
        self.security_events.append(event)
        
        # Log with appropriate level
        level_map = {
            ThreatLevel.LOW: "INFO",
            ThreatLevel.MEDIUM: "WARNING", 
            ThreatLevel.HIGH: "ERROR",
            ThreatLevel.CRITICAL: "CRITICAL"
        }
        
        print(f"[SECURITY-{level_map[threat_level]}] {attack_type.value.upper()}: {reason}")
    
    def get_security_stats(self) -> Dict[str, Any]:
        """Get security statistics"""
        if not self.security_events:
            return {"message": "No security events recorded"}
        
        total_events = len(self.security_events)
        blocked_events = sum(1 for e in self.security_events if e.blocked)
        
        attack_counts = defaultdict(int)
        for event in self.security_events:
            attack_counts[event.attack_type.value] += 1
        
        threat_counts = defaultdict(int)
        for event in self.security_events:
            threat_counts[event.threat_level.value] += 1
        
        recent_events = [
            {
                "timestamp": e.timestamp,
                "attack_type": e.attack_type.value,
                "threat_level": e.threat_level.value,
                "source_ip": e.source_ip,
                "blocked": e.blocked,
                "reason": e.reason
            }
            for e in list(self.security_events)[-10:]  # Last 10 events
        ]
        
        return {
            "total_events": total_events,
            "blocked_events": blocked_events,
            "block_rate": blocked_events / total_events if total_events > 0 else 0,
            "attack_types": dict(attack_counts),
            "threat_levels": dict(threat_counts),
            "blocked_ips": len(self.blocked_ips),
            "recent_events": recent_events
        }
    
    def cleanup_expired_blocks(self):
        """Clean up expired IP blocks"""
        now = time.time()
        expired_ips = [ip for ip, unblock_time in self.blocked_ips.items() if now >= unblock_time]
        
        for ip in expired_ips:
            del self.blocked_ips[ip]
    
    def generate_security_report(self) -> str:
        """Generate security report"""
        stats = self.get_security_stats()
        
        report = []
        report.append("=== SECURITY REPORT ===")
        report.append(f"Total Security Events: {stats.get('total_events', 0)}")
        report.append(f"Blocked Events: {stats.get('blocked_events', 0)}")
        report.append(f"Block Rate: {stats.get('block_rate', 0):.2%}")
        report.append(f"Currently Blocked IPs: {stats.get('blocked_ips', 0)}")
        report.append("")
        
        if 'attack_types' in stats:
            report.append("Attack Types:")
            for attack_type, count in stats['attack_types'].items():
                report.append(f"  {attack_type}: {count}")
            report.append("")
        
        if 'threat_levels' in stats:
            report.append("Threat Levels:")
            for threat_level, count in stats['threat_levels'].items():
                report.append(f"  {threat_level}: {count}")
            report.append("")
        
        if 'recent_events' in stats and stats['recent_events']:
            report.append("Recent Events:")
            for event in stats['recent_events'][-5:]:  # Last 5 events
                report.append(f"  {event['attack_type']} - {event['reason']}")
        
        return "\n".join(report)

# Global security validator
security_validator = EnhancedSecurityValidator()

# Decorator for security validation
def secure_input(context: str = "general"):
    """Decorator for input security validation"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Find input argument (assume first string argument)
            input_arg = None
            for arg in args:
                if isinstance(arg, str):
                    input_arg = arg
                    break
            
            if input_arg is not None:
                is_valid, errors, threat_level = security_validator.validate_input(
                    input_arg, context
                )
                
                if not is_valid:
                    raise SecurityError(f"Input validation failed: {'; '.join(errors)}")
                
                if threat_level == ThreatLevel.CRITICAL:
                    raise SecurityError("Critical security threat detected")
            
            return func(*args, **kwargs)
        return wrapper
    return decorator

class SecurityError(Exception):
    """Security-related errors"""
    pass

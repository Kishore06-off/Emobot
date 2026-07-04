import re
import html
import json
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum
from emobot.logger import logger

class ValidationLevel(Enum):
    STRICT = "strict"
    MODERATE = "moderate"
    LENIENT = "lenient"

class ThreatLevel(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class ValidationResult:
    is_valid: bool
    threat_level: ThreatLevel
    errors: List[str]
    warnings: List[str]
    sanitized_data: Optional[Any] = None
    metadata: Optional[Dict[str, Any]] = None

class InputValidator:
    """Comprehensive input validation and sanitization system"""
    
    def __init__(self, validation_level: ValidationLevel = ValidationLevel.MODERATE):
        self.validation_level = validation_level
        self._setup_patterns()
        self._setup_rules()
    
    def _setup_patterns(self):
        """Setup regex patterns for threat detection"""
        self.patterns = {
            # Injection patterns
            "sql_injection": [
                r"(?i)(union|select|insert|update|delete|drop|create|alter|exec|execute)\s",
                r"(?i)(\b(or|and)\s+\d+\s*=\s*\d+)",
                r"(?i)(\b(or|and)\s+['\"]?\w+['\"]?\s*=\s*['\"]?\w+['\"]?)",
                r"(?i)(--|#|\/\*|\*\/|;|')",
                r"(?i)(\b(xp_|sp_)\w+)",
                r"(?i)(\b(load_file|into\s+outfile)\b)"
            ],
            "xss": [
                r"(?i)(<script[^>]*>.*?</script>)",
                r"(?i)(javascript:|vbscript:|data:)",
                r"(?i)(on\w+\s*=)",
                r"(?i)(<iframe[^>]*>)",
                r"(?i)(<object[^>]*>)",
                r"(?i)(<embed[^>]*>)",
                r"(?i)(<link[^>]*>)",
                r"(?i)(<meta[^>]*>)"
            ],
            "path_traversal": [
                r"(\.\.[\/\\])",
                r"(\/etc\/|\/bin\/|\/usr\/)",
                r"(\\windows\\system32\\)",
                r"(%2e%2e%2f|%2e%2e\\)",
                r"(\.\.\/|\.\.\\)"
            ],
            "command_injection": [
                r"(?i)(;|\||&|`|\$\(|\$\{)",
                r"(?i)(\b(nc|netcat|telnet|ssh|ftp|curl|wget)\b)",
                r"(?i)(\b(rm|mv|cp|cat|ls|ps|kill)\b)",
                r"(?i)(\b(python|perl|ruby|bash|sh|cmd|powershell)\b)"
            ],
            "ldap_injection": [
                r"(\*\))",
                r"(\(\|)",
                r"(\()",
                r"([*()\\])"
            ],
            "nosql_injection": [
                r"(\$where|\$ne|\$gt|\$lt|\$in|\$nin)",
                r"(\{.*\$.*\})",
                r"(;|\{|\})",
                r"(\.\./|\.\.\*)"
            ]
        }
        
        # Suspicious keywords
        self.suspicious_keywords = [
            "password", "secret", "token", "key", "auth", "admin",
            "root", "system", "config", "database", "backup",
            "exploit", "payload", "shell", "reverse", "bind"
        ]
    
    def _setup_rules(self):
        """Setup validation rules based on level"""
        self.rules = {
            ValidationLevel.STRICT: {
                "max_length": 500,
                "allowed_chars": r"^[a-zA-Z0-9\s.,!?;:'\"()-]+$",
                "no_html": True,
                "no_urls": True,
                "no_emails": True,
                "no_phone_numbers": True
            },
            ValidationLevel.MODERATE: {
                "max_length": 1000,
                "allowed_chars": r"^[^<>]+$",  # No angle brackets
                "no_html": True,
                "no_urls": False,
                "no_emails": False,
                "no_phone_numbers": False
            },
            ValidationLevel.LENIENT: {
                "max_length": 2000,
                "allowed_chars": None,  # Allow most characters
                "no_html": False,
                "no_urls": False,
                "no_emails": False,
                "no_phone_numbers": False
            }
        }
    
    def validate_text_input(self, input_data: str, context: str = "general") -> ValidationResult:
        """Validate and sanitize text input"""
        errors = []
        warnings = []
        threat_level = ThreatLevel.LOW
        
        if not isinstance(input_data, str):
            return ValidationResult(
                is_valid=False,
                threat_level=ThreatLevel.HIGH,
                errors=["Input must be a string"],
                warnings=warnings
            )
        
        # Length validation
        max_length = self.rules[self.validation_level]["max_length"]
        if len(input_data) > max_length:
            errors.append(f"Input exceeds maximum length of {max_length} characters")
            threat_level = max(threat_level, ThreatLevel.MEDIUM)
        
        # Character validation
        allowed_pattern = self.rules[self.validation_level]["allowed_chars"]
        if allowed_pattern and not re.match(allowed_pattern, input_data):
            errors.append("Input contains invalid characters")
            threat_level = max(threat_level, ThreatLevel.MEDIUM)
        
        # HTML validation
        if self.rules[self.validation_level]["no_html"]:
            if self._contains_html(input_data):
                errors.append("HTML content not allowed")
                threat_level = max(threat_level, ThreatLevel.HIGH)
        
        # URL validation
        if self.rules[self.validation_level]["no_urls"]:
            if self._contains_urls(input_data):
                warnings.append("URLs detected")
                threat_level = max(threat_level, ThreatLevel.LOW)
        
        # Email validation
        if self.rules[self.validation_level]["no_emails"]:
            if self._contains_emails(input_data):
                warnings.append("Email addresses detected")
                threat_level = max(threat_level, ThreatLevel.LOW)
        
        # Threat pattern detection
        detected_threats = self._detect_threats(input_data)
        if detected_threats:
            errors.extend([f"Threat detected: {threat}" for threat in detected_threats])
            threat_level = max(threat_level, ThreatLevel.CRITICAL)
        
        # Suspicious keywords
        suspicious_found = self._check_suspicious_keywords(input_data)
        if suspicious_found:
            warnings.extend([f"Suspicious keyword: {keyword}" for keyword in suspicious_found])
            threat_level = max(threat_level, ThreatLevel.MEDIUM)
        
        # Sanitize input
        sanitized_data = self._sanitize_text(input_data)
        
        is_valid = len(errors) == 0 and threat_level != ThreatLevel.CRITICAL
        
        return ValidationResult(
            is_valid=is_valid,
            threat_level=threat_level,
            errors=errors,
            warnings=warnings,
            sanitized_data=sanitized_data,
            metadata={
                "original_length": len(input_data),
                "sanitized_length": len(sanitized_data),
                "detected_threats": detected_threats,
                "suspicious_keywords": suspicious_found
            }
        )
    
    def validate_json_input(self, input_data: Union[str, dict], context: str = "general") -> ValidationResult:
        """Validate and sanitize JSON input"""
        errors = []
        warnings = []
        threat_level = ThreatLevel.LOW
        
        try:
            if isinstance(input_data, str):
                json_data = json.loads(input_data)
            else:
                json_data = input_data
            
            # Validate JSON structure
            if not isinstance(json_data, dict):
                errors.append("JSON must be an object")
                threat_level = max(threat_level, ThreatLevel.MEDIUM)
                return ValidationResult(
                    is_valid=False,
                    threat_level=threat_level,
                    errors=errors,
                    warnings=warnings
                )
            
            # Recursively validate all string values
            sanitized_json = {}
            for key, value in json_data.items():
                if isinstance(value, str):
                    result = self.validate_text_input(value, f"{context}.{key}")
                    if not result.is_valid:
                        errors.extend([f"{key}: {error}" for error in result.errors])
                        threat_level = max(threat_level, result.threat_level)
                    warnings.extend([f"{key}: {warning}" for warning in result.warnings])
                    sanitized_json[key] = result.sanitized_data
                elif isinstance(value, dict):
                    nested_result = self.validate_json_input(value, f"{context}.{key}")
                    if not nested_result.is_valid:
                        errors.extend([f"{key}: {error}" for error in nested_result.errors])
                        threat_level = max(threat_level, nested_result.threat_level)
                    warnings.extend([f"{key}: {warning}" for warning in nested_result.warnings])
                    sanitized_json[key] = nested_result.sanitized_data
                else:
                    sanitized_json[key] = value
            
            is_valid = len(errors) == 0 and threat_level != ThreatLevel.CRITICAL
            
            return ValidationResult(
                is_valid=is_valid,
                threat_level=threat_level,
                errors=errors,
                warnings=warnings,
                sanitized_data=sanitized_json,
                metadata={"json_keys": list(json_data.keys())}
            )
            
        except json.JSONDecodeError as e:
            errors.append(f"Invalid JSON: {e}")
            threat_level = max(threat_level, ThreatLevel.HIGH)
            return ValidationResult(
                is_valid=False,
                threat_level=threat_level,
                errors=errors,
                warnings=warnings
            )
    
    def _contains_html(self, text: str) -> bool:
        """Check if text contains HTML"""
        html_patterns = [
            r"<[^>]+>",  # HTML tags
            r"&[a-zA-Z]+;",  # HTML entities
            r"&#\d+;",  # Numeric entities
        ]
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in html_patterns)
    
    def _contains_urls(self, text: str) -> bool:
        """Check if text contains URLs"""
        url_patterns = [
            r"https?://[^\s]+",
            r"www\.[^\s]+",
            r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}[^\s]*",
        ]
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in url_patterns)
    
    def _contains_emails(self, text: str) -> bool:
        """Check if text contains email addresses"""
        email_pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        return bool(re.search(email_pattern, text))
    
    def _detect_threats(self, text: str) -> List[str]:
        """Detect various threat patterns"""
        detected = []
        
        for threat_type, patterns in self.patterns.items():
            for pattern in patterns:
                if re.search(pattern, text):
                    detected.append(threat_type)
                    break
        
        return detected
    
    def _check_suspicious_keywords(self, text: str) -> List[str]:
        """Check for suspicious keywords"""
        found = []
        text_lower = text.lower()
        
        for keyword in self.suspicious_keywords:
            if keyword in text_lower:
                found.append(keyword)
        
        return found
    
    def _sanitize_text(self, text: str) -> str:
        """Sanitize text input"""
        # HTML escape
        sanitized = html.escape(text)
        
        # Remove potentially dangerous characters
        if self.validation_level == ValidationLevel.STRICT:
            # Remove all non-alphanumeric characters except basic punctuation
            sanitized = re.sub(r"[^a-zA-Z0-9\s.,!?;:'\"()-]", "", sanitized)
        elif self.validation_level == ValidationLevel.MODERATE:
            # Remove angle brackets and other dangerous chars
            sanitized = re.sub(r"[<>{}\\]", "", sanitized)
        
        # Normalize whitespace
        sanitized = re.sub(r"\s+", " ", sanitized).strip()
        
        return sanitized

class WebSocketValidator:
    """Validator for WebSocket messages"""
    
    def __init__(self):
        self.text_validator = InputValidator(ValidationLevel.MODERATE)
        self.json_validator = InputValidator(ValidationLevel.MODERATE)
    
    def validate_websocket_message(self, message: str) -> ValidationResult:
        """Validate WebSocket message"""
        try:
            # Parse JSON
            data = json.loads(message)
            
            # Validate structure
            if not isinstance(data, dict):
                return ValidationResult(
                    is_valid=False,
                    threat_level=ThreatLevel.MEDIUM,
                    errors=["Message must be a JSON object"],
                    warnings=[]
                )
            
            # Check required fields
            if "type" not in data:
                return ValidationResult(
                    is_valid=False,
                    threat_level=ThreatLevel.MEDIUM,
                    errors=["Message missing 'type' field"],
                    warnings=[]
                )
            
            # Validate based on message type
            message_type = data["type"]
            
            if message_type == "chat":
                if "text" not in data:
                    return ValidationResult(
                        is_valid=False,
                        threat_level=ThreatLevel.MEDIUM,
                        errors=["Chat message missing 'text' field"],
                        warnings=[]
                    )
                
                # Validate text content
                text_result = self.text_validator.validate_text_input(data["text"], "websocket.chat")
                return text_result
            
            elif message_type in ["ping", "pong"]:
                # Ping/pong messages are simple
                return ValidationResult(
                    is_valid=True,
                    threat_level=ThreatLevel.LOW,
                    errors=[],
                    warnings=[]
                )
            
            else:
                # Unknown message type
                return ValidationResult(
                    is_valid=False,
                    threat_level=ThreatLevel.LOW,
                    errors=[f"Unknown message type: {message_type}"],
                    warnings=[]
                )
        
        except json.JSONDecodeError as e:
            return ValidationResult(
                is_valid=False,
                threat_level=ThreatLevel.HIGH,
                errors=[f"Invalid JSON: {e}"],
                warnings=[]
            )

# Global validators
input_validator = InputValidator(ValidationLevel.MODERATE)
websocket_validator = WebSocketValidator()

def validate_input(input_data: Any, input_type: str = "text", context: str = "general") -> ValidationResult:
    """Convenience function for input validation"""
    if input_type == "text":
        return input_validator.validate_text_input(input_data, context)
    elif input_type == "json":
        return input_validator.validate_json_input(input_data, context)
    elif input_type == "websocket":
        return websocket_validator.validate_websocket_message(input_data)
    else:
        return ValidationResult(
            is_valid=False,
            threat_level=ThreatLevel.MEDIUM,
            errors=[f"Unknown input type: {input_type}"],
            warnings=[]
        )

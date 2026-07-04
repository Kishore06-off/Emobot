import os
import sys
from typing import Dict, List, Optional
from dataclasses import dataclass

@dataclass
class ConfigRequirement:
    """Configuration requirement definition"""
    key: str
    required: bool = True
    default_value: Optional[str] = None
    description: str = ""
    validation_func: Optional[callable] = None

class ConfigValidator:
    """Validates and manages environment configuration"""
    
    def __init__(self):
        self.requirements: List[ConfigRequirement] = [
            ConfigRequirement(
                key="GROQ_API_KEY",
                required=True,
                description="Groq API key for LLM response generation",
                validation_func=lambda x: x.startswith("gsk_") if x else False
            ),
            ConfigRequirement(
                key="EMOBOT_PERSONALITY",
                required=False,
                default_value="default",
                description="Personality seed for emotion engine (default, volatile, stoic)"
            ),
            ConfigRequirement(
                key="EMOBOT_SESSION_TIMEOUT",
                required=False,
                default_value="3600",
                description="Session timeout in seconds",
                validation_func=lambda x: x.isdigit() if x else False
            ),
            ConfigRequirement(
                key="EMOBOT_LOG_LEVEL",
                required=False,
                default_value="INFO",
                description="Logging level (DEBUG, INFO, WARNING, ERROR)",
                validation_func=lambda x: x.upper() in ["DEBUG", "INFO", "WARNING", "ERROR"] if x else False
            ),
            ConfigRequirement(
                key="EMOBOT_LOG_FILE",
                required=False,
                description="Path to log file (optional)"
            ),
            ConfigRequirement(
                key="EMOBOT_MAX_SESSIONS",
                required=False,
                default_value="100",
                description="Maximum concurrent sessions",
                validation_func=lambda x: x.isdigit() if x else False
            ),
            ConfigRequirement(
                key="EMOBOT_DB_PATH",
                required=False,
                default_value="./data",
                description="Database storage path"
            )
        ]
        
        self.config: Dict[str, str] = {}
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def load_env_file(self, env_path: str = ".env") -> bool:
        """Load environment variables from .env file"""
        if not os.path.exists(env_path):
            self.warnings.append(f".env file not found at {env_path}")
            return False
        
        try:
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"\'')
                        os.environ[key] = value
            return True
        except Exception as e:
            self.errors.append(f"Error loading .env file: {e}")
            return False
    
    def validate_config(self) -> bool:
        """Validate all configuration requirements"""
        self.errors.clear()
        self.warnings.clear()
        self.config.clear()
        
        # Load .env file first
        self.load_env_file()
        
        for req in self.requirements:
            value = os.getenv(req.key)
            
            if value is None:
                if req.required:
                    self.errors.append(f"Required environment variable {req.key} is missing")
                else:
                    value = req.default_value
                    self.warnings.append(f"Using default value for {req.key}: {value}")
            else:
                self.config[req.key] = value
            
            if value is not None and req.validation_func:
                try:
                    if not req.validation_func(value):
                        self.errors.append(f"Invalid value for {req.key}: {value}")
                except Exception as e:
                    self.errors.append(f"Validation error for {req.key}: {e}")
        
        return len(self.errors) == 0
    
    def get_config_value(self, key: str, default: Optional[str] = None) -> str:
        """Get configuration value with fallback"""
        return self.config.get(key, os.getenv(key, default))
    
    def print_validation_report(self):
        """Print validation results"""
        if self.errors:
            print("❌ Configuration Errors:")
            for error in self.errors:
                print(f"  - {error}")
            print("\nPlease fix these errors before starting the server.")
            return False
        
        print("✅ Configuration Valid")
        
        if self.warnings:
            print("\n⚠️  Warnings:")
            for warning in self.warnings:
                print(f"  - {warning}")
        
        print("\n📋 Current Configuration:")
        for req in self.requirements:
            value = self.get_config_value(req.key)
            if req.key == "GROQ_API_KEY" and value:
                value = "gsk_***"  # Hide API key
            print(f"  {req.key}: {value}")
        
        return True
    
    def ensure_directories(self):
        """Ensure required directories exist"""
        db_path = self.get_config_value("EMOBOT_DB_PATH", "./data")
        if not os.path.exists(db_path):
            os.makedirs(db_path, exist_ok=True)
            print(f"Created directory: {db_path}")

# Global validator instance
config_validator = ConfigValidator()

def validate_and_print():
    """Validate configuration and print results"""
    if not config_validator.validate_config():
        config_validator.print_validation_report()
        sys.exit(1)
    
    config_validator.print_validation_report()
    config_validator.ensure_directories()
    return True

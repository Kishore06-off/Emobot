"""
Emobot Package - Emotional AI System
"""

__version__ = "3.0.0"
__author__ = "Emobot Team"

# Core imports that are commonly used
from .core.engine import EmotionEngine
from .session_manager import session_manager, UserSession
from .config_validator import config_validator

# Developmental system imports
from .developmental.emotional_development import EmotionalDevelopmentSystem
from .developmental.learning_engine import LearningEngine

__all__ = [
    'EmotionEngine',
    'session_manager', 
    'UserSession',
    'config_validator',
    'EmotionalDevelopmentSystem',
    'LearningEngine'
]

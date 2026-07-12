import os
import json
import time
from typing import Dict, List, Optional
from emobot.core.liquids import LiquidState
from emobot.config_validator import config_validator
from emobot.logger import logger

class LongTermMemory:
    def __init__(self, session_id: str = None):
        self.session_id = session_id or "default"
        self.baselines = LiquidState()
        self.user_preferences: Dict[str, any] = {}
        self.conversation_patterns: Dict[str, float] = {}
        self.personality_adaptations: Dict[str, float] = {}
        self.memory_file = None
        self._load_memory()
    
    def _load_memory(self):
        """Load long-term memory from file"""
        try:
            base_dir = config_validator.get_config_value("EMOBOT_DB_PATH", "./data")
            self.memory_file = os.path.join(base_dir, f"long_term_memory_{self.session_id}.json")
            
            if os.path.exists(self.memory_file):
                with open(self.memory_file, 'r') as f:
                    data = json.load(f)
                    
                # Load baselines
                if 'baselines' in data:
                    for key, value in data['baselines'].items():
                        if hasattr(self.baselines, key):
                            setattr(self.baselines, key, value)
                
                # Load other memory components
                self.user_preferences = data.get('user_preferences', {})
                self.conversation_patterns = data.get('conversation_patterns', {})
                self.personality_adaptations = data.get('personality_adaptations', {})
                
                logger.info(f"Loaded long-term memory from {self.memory_file}")
            else:
                logger.info("No existing long-term memory file, starting fresh")
                
        except Exception as e:
            logger.error(f"Error loading long-term memory: {e}")
            # Start with defaults if loading fails
            self.user_preferences = {}
            self.conversation_patterns = {}
            self.personality_adaptations = {}
    
    def _save_memory(self):
        """Save long-term memory to file"""
        try:
            if not self.memory_file:
                return
                
            data = {
                'baselines': self.baselines.to_dict(),
                'user_preferences': self.user_preferences,
                'conversation_patterns': self.conversation_patterns,
                'personality_adaptations': self.personality_adaptations,
                'last_updated': time.time()
            }
            
            with open(self.memory_file, 'w') as f:
                json.dump(data, f, indent=2)
                
            logger.debug(f"Saved long-term memory to {self.memory_file}")
            
        except Exception as e:
            logger.error(f"Error saving long-term memory: {e}")
    
    def get_baselines(self):
        """Get current emotional baselines"""
        return self.baselines
    
    def update_user_preference(self, key: str, value: any):
        """Update a user preference in long-term memory"""
        self.user_preferences[key] = value
        self._save_memory()
        logger.debug(f"Updated user preference: {key} = {value}")
    
    def record_conversation_pattern(self, pattern_type: str, weight: float = 1.0):
        """Record conversation patterns for learning"""
        if pattern_type not in self.conversation_patterns:
            self.conversation_patterns[pattern_type] = 0.0
        
        # Incremental learning with decay
        self.conversation_patterns[pattern_type] = (
            self.conversation_patterns[pattern_type] * 0.9 + weight * 0.1
        )
        self._save_memory()
    
    def adapt_personality(self, trait: str, adaptation: float):
        """Adapt personality traits based on interactions"""
        if trait not in self.personality_adaptations:
            self.personality_adaptations[trait] = 0.0
        
        # Slow adaptation to avoid rapid personality changes
        self.personality_adaptations[trait] = (
            self.personality_adaptations[trait] * 0.95 + adaptation * 0.05
        )
        self._save_memory()
        logger.debug(f"Adapted personality trait {trait}: {self.personality_adaptations[trait]:.3f}")
    
    def get_memory_summary(self) -> Dict:
        """Get a summary of long-term memory"""
        return {
            'baselines': self.baselines.to_dict(),
            'user_preferences_count': len(self.user_preferences),
            'conversation_patterns': dict(sorted(self.conversation_patterns.items(), 
                                              key=lambda x: x[1], reverse=True)[:5]),
            'personality_adaptations': self.personality_adaptations,
            'memory_file': self.memory_file
        }
    
    def get_relevant_context(self, current_state: Dict, user_input: str) -> Optional[str]:
        """Get relevant long-term memory context for current interaction"""
        context_parts = []
        
        # Check for strong conversation patterns
        if 'formal' in self.conversation_patterns and self.conversation_patterns['formal'] > 0.7:
            context_parts.append("User prefers formal communication")
        elif 'casual' in self.conversation_patterns and self.conversation_patterns['casual'] > 0.7:
            context_parts.append("User prefers casual communication")
        
        # Check for user preferences
        if 'name' in self.user_preferences:
            context_parts.append(f"User's name is {self.user_preferences['name']}")
        
        # Check personality adaptations
        if any(abs(v) > 0.3 for v in self.personality_adaptations.values()):
            significant_traits = {k: v for k, v in self.personality_adaptations.items() if abs(v) > 0.3}
            context_parts.append(f"Personality adaptations: {significant_traits}")
        
        return " | ".join(context_parts) if context_parts else None
    
    def reset_memory(self):
        """Reset long-term memory to defaults"""
        self.baselines = LiquidState()
        self.user_preferences = {}
        self.conversation_patterns = {}
        self.personality_adaptations = {}
        self._save_memory()
        logger.warning("Long-term memory reset to defaults")
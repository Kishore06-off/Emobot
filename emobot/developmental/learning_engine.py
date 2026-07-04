import asyncio
import time
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from emobot.logger import logger
from emobot.developmental.emotional_development import EmotionalDevelopmentSystem, EnvironmentalType, DevelopmentalStage, emotional_development
from emobot.core.liquids import LiquidState

@dataclass
class LearningExperience:
    """Represents a single learning experience"""
    timestamp: float
    user_input: str
    user_id: str
    environmental_type: EnvironmentalType
    emotional_before: Dict[str, float]
    emotional_after: Dict[str, float]
    bot_response: str
    learning_outcome: str

class LearningEngine:
    """Integrates developmental learning with the emotion engine"""
    
    def __init__(self, developmental_system: EmotionalDevelopmentSystem):
        self.dev_system = developmental_system
        self.learning_history: List[LearningExperience] = []
        self.sleep_cycle_interval = 3600  # 1 hour between sleep cycles
        self.last_sleep_cycle = time.time()
        self.learning_rate = 0.1  # How quickly the system learns
        self.memory_consolidation_threshold = 50  # Experiences before consolidation
        
    def integrate_learning_with_emotion_engine(self, liquid_state: LiquidState, 
                                            user_input: str, user_id: str, 
                                            bot_response: str) -> LiquidState:
        """Integrate developmental learning with emotion processing"""
        
        # Capture emotional state before processing
        emotional_before = liquid_state.to_dict().copy()
        
        # Process developmental experience
        self.dev_system.process_developmental_experience(
            user_input, user_id, emotional_before, bot_response
        )
        
        # Apply developmental modifications to emotional state
        modified_state = self._apply_developmental_modifications(liquid_state, emotional_before)
        
        # Capture emotional state after processing
        emotional_after = modified_state.to_dict().copy()
        
        # Store learning experience
        experience = LearningExperience(
            timestamp=time.time(),
            user_input=user_input,
            user_id=user_id,
            environmental_type=self.dev_system.current_environment,
            emotional_before=emotional_before,
            emotional_after=emotional_after,
            bot_response=bot_response,
            learning_outcome=self._determine_learning_outcome(emotional_before, emotional_after)
        )
        
        self.learning_history.append(experience)
        
        # Check if sleep cycle is needed
        self._check_sleep_cycle()
        
        return modified_state
    
    def _apply_developmental_modifications(self, liquid_state: LiquidState, 
                                        emotional_context: Dict[str, float]) -> LiquidState:
        """Apply developmental learning modifications to emotional state"""
        
        # Get developmental state
        dev_state = self.dev_system.get_developmental_state()
        
        # Apply baseline emotional shifts based on personality and environment
        modified_state = LiquidState()
        
        for emotion in ["luminos", "calmos", "rushite", "tensin", "bondin"]:
            # Start with current value
            current_value = getattr(liquid_state, emotion)
            
            # Apply developmental baseline influence
            baseline_influence = dev_state["emotional_baseline"].get(emotion, 0.5)
            personality_modulation = self._get_personality_modulation(emotion, dev_state["personality_traits"])
            environmental_modulation = self._get_environmental_modulation(emotion, dev_state["environmental_type"])
            
            # Trauma effects
            trauma_modulation = self._get_trauma_modulation(emotion)
            
            # Attachment effects
            attachment_modulation = self._get_attachment_modulation(emotion)
            
            # Combine all influences
            combined_influence = (
                current_value * 0.4 +  # Current state (40%)
                baseline_influence * 0.2 +  # Baseline (20%)
                personality_modulation * 0.15 +  # Personality (15%)
                environmental_modulation * 0.15 +  # Environment (15%)
                trauma_modulation * 0.05 +  # Trauma (5%)
                attachment_modulation * 0.05   # Attachment (5%)
            )
            
            # Apply developmental stage constraints
            combined_influence = self._apply_stage_constraints(emotion, combined_influence)
            
            setattr(modified_state, emotion, combined_influence)
        
        return modified_state
    
    def _get_personality_modulation(self, emotion: str, personality_traits: Dict[str, float]) -> float:
        """Get personality-based emotional modulation"""
        modulation = 0.5  # Neutral baseline
        
        if emotion == "luminos":  # Happiness
            if personality_traits.get("extraversion", 0.5) > 0.7:
                modulation += 0.1
            if personality_traits.get("neuroticism", 0.3) > 0.7:
                modulation -= 0.1
            if personality_traits.get("openness", 0.5) > 0.7:
                modulation += 0.05
        
        elif emotion == "tensin":  # Stress
            if personality_traits.get("neuroticism", 0.3) > 0.7:
                modulation += 0.15
            if personality_traits.get("resilience", 0.5) > 0.7:
                modulation -= 0.1
            if personality_traits.get("conscientiousness", 0.5) > 0.7:
                modulation -= 0.05
        
        elif emotion == "bondin":  # Bonding
            if personality_traits.get("agreeableness", 0.5) > 0.7:
                modulation += 0.1
            if personality_traits.get("empathy", 0.6) > 0.7:
                modulation += 0.05
            if personality_traits.get("neuroticism", 0.3) > 0.7:
                modulation -= 0.05
        
        elif emotion == "calmos":  # Calmness
            if personality_traits.get("conscientiousness", 0.5) > 0.7:
                modulation += 0.1
            if personality_traits.get("resilience", 0.5) > 0.7:
                modulation += 0.05
            if personality_traits.get("neuroticism", 0.3) > 0.7:
                modulation -= 0.1
        
        elif emotion == "rushite":  # Excitement
            if personality_traits.get("openness", 0.5) > 0.7:
                modulation += 0.1
            if personality_traits.get("extraversion", 0.5) > 0.7:
                modulation += 0.05
            if personality_traits.get("conscientiousness", 0.5) > 0.7:
                modulation -= 0.05
        
        return max(0.0, min(1.0, modulation))
    
    def _get_environmental_modulation(self, emotion: str, environment: str) -> float:
        """Get environment-based emotional modulation"""
        modulation = 0.5  # Neutral baseline
        
        if environment == EnvironmentalType.NURTURING.value:
            if emotion == "luminos":
                modulation += 0.1
            elif emotion == "bondin":
                modulation += 0.1
            elif emotion == "tensin":
                modulation -= 0.1
        
        elif environment == EnvironmentalType.TENSE.value:
            if emotion == "tensin":
                modulation += 0.15
            elif emotion == "calmos":
                modulation -= 0.1
            elif emotion == "bondin":
                modulation -= 0.05
        
        elif environment == EnvironmentalType.NEGLECTFUL.value:
            if emotion == "bondin":
                modulation -= 0.15
            elif emotion == "luminos":
                modulation -= 0.05
            elif emotion == "tensin":
                modulation += 0.05
        
        elif environment == EnvironmentalType.CHAOTIC.value:
            if emotion == "rushite":
                modulation += 0.1
            elif emotion == "tensin":
                modulation += 0.05
            elif emotion == "calmos":
                modulation -= 0.1
        
        return max(0.0, min(1.0, modulation))
    
    def _get_trauma_modulation(self, emotion: str) -> float:
        """Get trauma-based emotional modulation"""
        modulation = 0.0  # No effect by default
        
        for trauma in self.dev_system.traumas:
            if trauma.impact_decay > 0.1:  # Only active traumas
                if trauma.trauma_type == "emotional_abuse":
                    if emotion == "tensin":
                        modulation += 0.1 * trauma.impact_decay
                    elif emotion == "bondin":
                        modulation -= 0.05 * trauma.impact_decay
                
                elif trauma.trauma_type == "emotional_neglect":
                    if emotion == "bondin":
                        modulation -= 0.1 * trauma.impact_decay
                    elif emotion == "calmos":
                        modulation -= 0.05 * trauma.impact_decay
                
                elif trauma.trauma_type == "abandonment":
                    if emotion == "tensin":
                        modulation += 0.15 * trauma.impact_decay
                    elif emotion == "bondin":
                        modulation -= 0.1 * trauma.impact_decay
        
        return max(-0.2, min(0.2, modulation))  # Cap trauma effects
    
    def _get_attachment_modulation(self, emotion: str) -> float:
        """Get attachment-based emotional modulation"""
        modulation = 0.0  # No effect by default
        
        if self.dev_system.primary_caregiver:
            primary_bond = self.dev_system.attachment_bonds.get(self.dev_system.primary_caregiver)
            if primary_bond:
                if primary_bond.bond_type == "secure":
                    if emotion == "bondin":
                        modulation += 0.05
                    elif emotion == "calmos":
                        modulation += 0.03
                    elif emotion == "tensin":
                        modulation -= 0.02
                
                elif primary_bond.bond_type == "anxious":
                    if emotion == "tensin":
                        modulation += 0.05
                    elif emotion == "bondin":
                        modulation += 0.02
                
                elif primary_bond.bond_type == "avoidant":
                    if emotion == "bondin":
                        modulation -= 0.05
                    elif emotion == "calmos":
                        modulation += 0.02
                
                elif primary_bond.bond_type == "disorganized":
                    if emotion == "tensin":
                        modulation += 0.03
                    if emotion == "rushite":
                        modulation += 0.02
        
        return modulation
    
    def _apply_stage_constraints(self, emotion: str, value: float) -> float:
        """Apply developmental stage constraints to emotions"""
        stage = self.dev_system.current_stage
        
        if stage == DevelopmentalStage.INFANCY:
            # Infants have limited emotional range
            if emotion == "rushite":  # Limited excitement
                value = min(value, 0.6)
            elif emotion == "calmos":  # Can be very calm
                pass  # No constraint
        
        elif stage == DevelopmentalStage.EARLY_CHILDHOOD:
            # Early childhood - more emotional range but still limited
            if emotion == "tensin":
                value = min(value, 0.8)  # Can't be extremely stressed
        
        elif stage == DevelopmentalStage.PLAY_AGE:
            # Play age - full emotional range developing
            pass  # No specific constraints
        
        elif stage == DevelopmentalStage.SCHOOL_AGE:
            # School age - complex emotions
            pass  # No specific constraints
        
        elif stage == DevelopmentalStage.ADOLESCENCE:
            # Adolescence - full emotional range with volatility
            if self.dev_system.personality_traits.get("neuroticism", 0.3) > 0.7:
                # Neurotic teens have more extreme emotions
                if value > 0.7:
                    value = min(1.0, value + 0.1)
                elif value < 0.3:
                    value = max(0.0, value - 0.1)
        
        return max(0.0, min(1.0, value))
    
    def _determine_learning_outcome(self, before: Dict[str, float], after: Dict[str, float]) -> str:
        """Determine the learning outcome from emotional changes"""
        # Calculate emotional change magnitude
        total_change = sum(abs(after[e] - before[e]) for e in before.keys())
        
        if total_change < 0.1:
            return "minimal_learning"
        elif total_change < 0.3:
            return "moderate_learning"
        elif total_change < 0.5:
            return "significant_learning"
        else:
            return "major_learning"
    
    def _check_sleep_cycle(self):
        """Check if sleep cycle is needed for consolidation"""
        current_time = time.time()
        
        # Check if enough time has passed or enough experiences accumulated
        time_passed = current_time - self.last_sleep_cycle
        experiences_count = len(self.learning_history)
        
        if (time_passed >= self.sleep_cycle_interval or 
            experiences_count >= self.memory_consolidation_threshold):
            
            # Trigger sleep cycle
            asyncio.create_task(self._trigger_sleep_cycle())
    
    async def _trigger_sleep_cycle(self):
        """Trigger a sleep cycle for memory consolidation"""
        logger.info("Starting sleep cycle for memory consolidation")
        
        # Enter sleep mode in developmental system
        await self.dev_system.enter_sleep_mode()
        
        # Update last sleep time
        self.last_sleep_cycle = time.time()
        
        # Clear some learning history to prevent memory bloat
        if len(self.learning_history) > self.memory_consolidation_threshold * 2:
            self.learning_history = self.learning_history[-self.memory_consolidation_threshold:]
        
        logger.info("Sleep cycle completed")
    
    def generate_developmental_response(self, current_emotions: Dict[str, float], 
                                     user_input: str, user_id: str) -> str:
        """Generate response based on developmental stage and learning"""
        return self.dev_system.generate_developmentally_appropriate_response(
            current_emotions, user_input, user_id
        )
    
    def get_learning_insights(self) -> Dict[str, Any]:
        """Get insights about the learning process"""
        if not self.learning_history:
            return {"message": "No learning history available"}
        
        # Analyze learning patterns
        recent_experiences = self.learning_history[-20:]  # Last 20 experiences
        
        environment_counts = {}
        outcome_counts = {}
        total_emotional_change = 0
        
        for exp in recent_experiences:
            env = exp.environmental_type.value
            outcome = exp.learning_outcome
            
            environment_counts[env] = environment_counts.get(env, 0) + 1
            outcome_counts[outcome] = outcome_counts.get(outcome, 0) + 1
            
            # Calculate emotional change
            change = sum(abs(exp.emotional_after[e] - exp.emotional_before[e]) 
                        for e in exp.emotional_before.keys())
            total_emotional_change += change
        
        # Get developmental state
        dev_state = self.dev_system.get_developmental_state()
        
        return {
            "developmental_stage": dev_state["stage"],
            "developmental_age": dev_state["developmental_age"],
            "recent_environments": environment_counts,
            "learning_outcomes": outcome_counts,
            "average_emotional_change": total_emotional_change / len(recent_experiences),
            "total_experiences": len(self.learning_history),
            "personality_traits": dev_state["personality_traits"],
            "primary_attachment": dev_state["primary_caregiver"],
            "trauma_count": len(dev_state["traumas"]),
            "achieved_milestones": dev_state["achieved_milestones"]
        }
    
    def reset_learning(self):
        """Reset the learning system (for testing or fresh start)"""
        self.learning_history.clear()
        self.last_sleep_cycle = time.time()
        logger.warning("Learning system reset")

# Create learning engine instance
learning_engine = LearningEngine(emotional_development)

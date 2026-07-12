import time
import os
from typing import Dict, Optional
import asyncio

# Import from the emobot package
from emobot.core.liquids import LiquidState
from emobot.core.decay import DecaySystem
from emobot.core.interactions import Interactions
from emobot.memory.short_term import ShortTermMemory
from emobot.memory.long_term import LongTermMemory
from emobot.memory.episodic import EpisodicMemory
from emobot.memory.conditioning import Conditioning
from emobot.config.settings import DECAY_CONSTANTS
from emobot.utils.logger import log
from emobot.developmental.emotional_development import EmotionalDevelopmentSystem
from emobot.developmental.learning_engine import LearningEngine

class EmotionEngine:
    def __init__(self, personality_seed: str = "default", session_id: str = None):
        self.session_id = session_id or "default"
        
        # Core emotional systems
        self.state = LiquidState()
        self.decay_sys = DecaySystem()
        self.stm = ShortTermMemory()
        self.ltm = LongTermMemory(session_id=self.session_id)
        self.episodic = EpisodicMemory(session_id=self.session_id)
        self.conditioning = Conditioning(self.ltm)
        self.interactions = Interactions()
        
        # Developmental learning system (session-specific)
        self.personality_seed = personality_seed
        self.developmental_system = EmotionalDevelopmentSystem()
        self.learning_engine = LearningEngine(self.developmental_system)
        
        # State lock for thread safety
        self._lock = asyncio.Lock()
        self.last_update = time.time()
        self.last_user_message_time = self.last_update
        self._initialize_personality()
        
    def _initialize_personality(self):
        """Initialize personality based on seed and developmental system"""
        # Apply personality seed to developmental system
        if self.personality_seed == "volatile":
            self.developmental_system.personality_traits["neuroticism"] = 0.8
            self.developmental_system.personality_traits["openness"] = 0.7
            self.developmental_system.emotional_baseline["rushite"] = 0.6
            self.developmental_system.emotional_baseline["tensin"] = 0.4
        elif self.personality_seed == "stoic":
            self.developmental_system.personality_traits["neuroticism"] = 0.2
            self.developmental_system.personality_traits["conscientiousness"] = 0.8
            self.developmental_system.emotional_baseline["calmos"] = 0.7
            self.developmental_system.emotional_baseline["tensin"] = 0.2
        elif self.personality_seed == "anxious":
            self.developmental_system.personality_traits["neuroticism"] = 0.9
            self.developmental_system.personality_traits["resilience"] = 0.3
            self.developmental_system.emotional_baseline["tensin"] = 0.6
            self.developmental_system.emotional_baseline["bondin"] = 0.3
        
        # Log initialization
        from emobot.utils.logger import log
        log.info(f"Initialized EmotionEngine with personality seed: {self.personality_seed}")
        log.info(f"Developmental stage: {self.developmental_system.current_stage.value}")
        
        self.last_update = time.time()
        
        # Personality & Trait Layer
        self.traits = self._initialize_traits(self.personality_seed)

    def _initialize_traits(self, seed=None):
        base_traits = {
            "sensitivity": 1.0,  
            "resilience": 1.0,   
            "inertia": 0.5       
        }
        
        if seed == "volatile":
            return {"sensitivity": 2.0, "resilience": 0.5, "inertia": 0.2}
        elif seed == "stoic":
            return {"sensitivity": 0.5, "resilience": 1.5, "inertia": 0.9}
        elif seed == "anxious":
            return {"sensitivity": 1.5, "resilience": 0.8, "inertia": 0.4}
        elif isinstance(seed, dict):
            return {**base_traits, **seed}
            
        # Default trait profile
        return {
            "sensitivity": 1.5,  # Higher = larger emotional swings
            "resilience": 1.2,   # Higher = faster decay to baseline
            "inertia": 0.8       # Higher = resists sudden shifts (smoothing)
        }

    def process_deltas(self, deltas, text, user_id=None):
        log.debug(f"Applying deltas: {deltas}")
        
        now = time.time()
        # Bound max delta-time
        delta_time = min(now - self.last_update, 3600)
        self.last_update = now

        is_user_message = text != "<tick>"
        if is_user_message:
            self.last_user_message_time = now

        # Capture emotional state before processing
        emotional_before = self.state.to_dict().copy()

        # 0. Idle drift when the companion has been left alone.
        if not is_user_message:
            idle_seconds = now - self.last_user_message_time
            if idle_seconds > 60:
                idle_factor = min((idle_seconds - 60) / 240.0, 1.0)
                self.state.bondin -= 0.01 + (0.02 * idle_factor)
                self.state.calmos -= 0.005 + (0.01 * idle_factor)
                self.state.tensin += 0.003 * idle_factor
                self.state.clamp()

        # 1. Compute unified episodic sensitivity (includes trauma + bonding effects)
        episodic_sensitivity = self.episodic.get_delta_sensitivity_multiplier()
        
        # 2. Apply immediate deltas with traits, inertia, momentum, and episodic weighting
        applied_deltas = {}
        
        for em, val in deltas.items():
            if not hasattr(self.state, em):
                continue
                
            # Apply base sensitivity trait
            val *= self.traits["sensitivity"]
            
            # Apply episodic sensitivity (trauma makes stress hit harder, bonding makes warmth count more)
            # This unified multiplier replaces old trauma_mult/trust_mult (already calculated in get_delta_sensitivity_multiplier)
            if em == "tensin":
                val *= min(episodic_sensitivity, 1.8)
            elif em == "bondin" and val > 0:
                val *= min(episodic_sensitivity, 1.6)
            else:
                val *= episodic_sensitivity

            recent_trend = self.stm.get_recent_trend(em)
            if recent_trend != 0.0:
                if val > 0 and recent_trend > 0:
                    val *= 1.0 + min(recent_trend, 0.4)
                elif val < 0 and recent_trend < 0:
                    val *= 1.0 + min(abs(recent_trend), 0.4)
                elif val > 0 and recent_trend < 0:
                    val *= max(0.6, 1.0 - min(abs(recent_trend), 0.4) * 0.5)
                elif val < 0 and recent_trend > 0:
                    val *= max(0.6, 1.0 - min(recent_trend, 0.4) * 0.5)

            current = getattr(self.state, em)
            
            # Apply Emotional Inertia (dampens sudden shifts based on current polarity)
            # Thresholds use the normalized 0-1 scale.
            if (val > 0 and current > 0.7) or (val < 0 and current < 0.3):
                # Harder to push it further when it's already extreme
                val *= (1.0 - self.traits["inertia"])
            elif (val > 0 and current < 0.3) or (val < 0 and current > 0.7):
                # Harder to reverse an extreme emotion instantly
                val *= (1.0 - self.traits["inertia"] * 0.5)

            applied_deltas[em] = val
            setattr(self.state, em, current + val)
            
        self.state.clamp()

        # 2. Apply liquid interactions (stress affects calmness, etc.)
        self.interactions.apply_rules(self.state)

        # 3. Decay toward homeostatic baselines (scaled by time elapsed and resilience)
        actual_delta_time = delta_time * self.traits["resilience"]  # Resilient bots decay faster
        self.decay_sys.apply_homeostasis(self.state, self.ltm.get_baselines(), actual_delta_time)

        # 4. Apply developmental learning modifications
        if user_id and is_user_message:
            # Generate developmental response
            developmental_response = self.developmental_system.generate_developmentally_appropriate_response(
                self.state.to_dict(), text, user_id
            )
            
            # Process developmental experience
            modified_state = self.learning_engine.integrate_learning_with_emotion_engine(
                self.state, text, user_id, developmental_response
            )
            
            # Apply the modified state
            for emotion in ["luminos", "calmos", "rushite", "tensin", "bondin"]:
                setattr(self.state, emotion, getattr(modified_state, emotion))

        # 5. Episodic Memory Check & Flashbulb recording
        state_dict = self.state.to_dict()
        
        # Agentic Behavior / Goal Seeking Flags
        proactive_action = None
        if state_dict.get("bondin", 0.5) < 0.2 and state_dict.get("tensin", 0.5) < 0.8:
            proactive_action = "seek_validation"
        elif state_dict.get("tensin", 0.5) > 0.85:
            proactive_action = "conflict_avoidance"

        if text != "<tick>":
            self.stm.add_interaction(text, applied_deltas)
            episode_type = self.episodic.check_and_record(text, state_dict)
            if episode_type:
                log.info(f"FLASHBULB MEMORY RECORDED: {episode_type}")
                
            self.conditioning.update_baselines(self.state, delta_time)
            self.stm.add_memory({"input": text, "state": state_dict})

        out_dict = self.state.to_dict()
        out_dict["_proactive"] = proactive_action
        
        # Add developmental information
        if user_id and text != "<tick>":
            dev_state = self.developmental_system.get_developmental_state()
            out_dict["_developmental_stage"] = dev_state["stage"]
            out_dict["_developmental_age"] = dev_state["developmental_age"]
            out_dict["_environmental_type"] = dev_state["environmental_type"]
        
        # Emotion Blending (Complex States)
        if out_dict["luminos"] > 0.7 and out_dict["bondin"] > 0.7:
            out_dict["_blended"] = "Joyful Connection"
        elif out_dict["tensin"] > 0.7 and out_dict["rushite"] > 0.7:
            out_dict["_blended"] = "Panic"
        elif out_dict["calmos"] > 0.7 and out_dict["bondin"] > 0.6:
            out_dict["_blended"] = "Peaceful Trust"
        elif out_dict["tensin"] > 0.6 and out_dict["calmos"] > 0.6:
            out_dict["_blended"] = "Suppressed Anxiety"
        else:
            out_dict["_blended"] = "Neutral"

        return out_dict

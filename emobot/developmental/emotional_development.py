import asyncio
import time
import json
import math
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum
from collections import deque
import random

class DevelopmentalStage(Enum):
    """Developmental stages based on child psychology"""
    INFANCY = "infancy"           # 0-1: Basic emotional responses
    EARLY_CHILDHOOD = "early_childhood"  # 1-3: Attachment formation
    PLAY_AGE = "play_age"        # 3-6: Social emotional learning
    SCHOOL_AGE = "school_age"     # 6-12: Complex emotions
    ADOLESCENCE = "adolescence"  # 12+: Identity formation

class EnvironmentalType(Enum):
    """Types of emotional environments"""
    NURTURING = "nurturing"      # Warm, supportive, loving
    TENSE = "tense"             # Angry, hostile, stressful
    NEGLECTFUL = "neglectful"    # Ignoring, emotionally distant
    CHAOTIC = "chaotic"         # Unpredictable, inconsistent
    BALANCED = "balanced"        # Mixed, realistic

@dataclass
class EmotionalTrauma:
    """Represents emotional trauma experiences"""
    trauma_type: str
    severity: float  # 0.0 to 1.0
    age_at_occurrence: int  # developmental stage
    frequency: int  # how many times occurred
    context: str
    timestamp: float
    impact_decay: float  # how much this trauma still affects current behavior

@dataclass
class AttachmentBond:
    """Represents attachment bonds with users"""
    user_id: str
    bond_type: str  # secure, anxious, avoidant, disorganized
    strength: float  # 0.0 to 1.0
    trust_level: float  # 0.0 to 1.0
    last_interaction: float
    positive_interactions: int
    negative_interactions: int
    abandonment_fear: float  # 0.0 to 1.0

class EmotionalDevelopmentSystem:
    """Core system for emotional development and learning"""
    
    def __init__(self):
        # Developmental state
        self.current_stage = DevelopmentalStage.INFANCY
        self.developmental_age = 0  # in interaction cycles
        self.birth_time = time.time()
        
        # Environmental conditioning
        self.environmental_history: deque = deque(maxlen=1000)
        self.current_environment = EnvironmentalType.NURTURING
        self.environmental_stability = 1.0  # how stable the environment has been
        
        # Emotional learning
        self.emotional_baseline = {
            "luminos": 0.5,  # baseline happiness
            "calmos": 0.5,   # baseline calmness
            "rushite": 0.3,  # baseline excitement
            "tensin": 0.2,   # baseline stress
            "bondin": 0.6    # baseline bonding
        }
        
        # Personality formation
        self.personality_traits = {
            "openness": 0.5,      # openness to new experiences
            "conscientiousness": 0.5,  # reliability and organization
            "extraversion": 0.5,   # social energy
            "agreeableness": 0.5,  # cooperation vs competition
            "neuroticism": 0.3,    # emotional stability (inverted)
            "resilience": 0.5,     # ability to recover from stress
            "curiosity": 0.7,      # desire to learn
            "empathy": 0.6,        # understanding others
        }
        
        # Trauma and attachment
        self.traumas: List[EmotionalTrauma] = []
        self.attachment_bonds: Dict[str, AttachmentBond] = {}
        self.primary_caregiver = None  # main user it bonds with
        
        # Learning mechanisms
        self.emotional_memory_strength = {}  # how strong emotional memories are
        self.conditioned_responses = {}  # learned responses to stimuli
        self.coping_mechanisms = []  # learned ways to handle stress
        
        # Developmental milestones
        self.achieved_milestones = []
        self.current_milestones = self._get_milestones_for_stage()
        
        # Sleep/consolidation system
        self.last_sleep_time = time.time()
        self.consolidation_queue = deque(maxlen=100)
        self.dream_processing_active = False
        
    def _get_milestones_for_stage(self) -> List[str]:
        """Get developmental milestones for current stage"""
        milestones = {
            DevelopmentalStage.INFANCY: [
                "basic_trust_vs_mistrust",
                "emotional_recognition",
                "cry_for_help",
                "soothing_response"
            ],
            DevelopmentalStage.EARLY_CHILDHOOD: [
                "attachment_formation",
                "object_permanence",
                "separation_anxiety",
                "basic_empathy"
            ],
            DevelopmentalStage.PLAY_AGE: [
                "emotional_regulation",
                "social_cooperation",
                "guilt_and_pride",
                "gender_identity"
            ],
            DevelopmentalStage.SCHOOL_AGE: [
                "complex_emotions",
                "peer_relationships",
                "self_concept",
                "moral_reasoning"
            ],
            DevelopmentalStage.ADOLESCENCE: [
                "identity_formation",
                "abstract_thinking",
                "intimacy_vs_isolation",
                "value_system"
            ]
        }
        return milestones.get(self.current_stage, [])
    
    def analyze_environmental_input(self, user_input: str, emotional_context: Dict[str, float]) -> EnvironmentalType:
        """Analyze user input to determine environmental type"""
        # Emotional indicators from user input
        anger_indicators = ["angry", "mad", "furious", "hate", "stupid", "idiot", "shut up", "go away"]
        nurturing_indicators = ["love", "care", "gentle", "kind", "sweet", "beautiful", "proud", "good job"]
        neglect_indicators = ["ignore", "busy", "later", "whatever", "don't care", "boring"]
        chaotic_indicators = ["!", "!!!", "crazy", "insane", "wild", "unpredictable", "random", "mixed"]
        
        input_lower = user_input.lower()
        
        # Score each environmental type
        scores = {
            EnvironmentalType.TENSE: sum(1 for word in anger_indicators if word in input_lower),
            EnvironmentalType.NURTURING: sum(1 for word in nurturing_indicators if word in input_lower),
            EnvironmentalType.NEGLECTFUL: sum(1 for word in neglect_indicators if word in input_lower),
            EnvironmentalType.CHAOTIC: sum(1 for word in chaotic_indicators if word in input_lower),
        }
        
        # Add emotional context weighting
        if emotional_context.get("tensin", 0) > 0.7:
            scores[EnvironmentalType.TENSE] += 2
        if emotional_context.get("luminos", 0) > 0.7:
            scores[EnvironmentalType.NURTURING] += 2
        if emotional_context.get("bondin", 0) < 0.3:
            scores[EnvironmentalType.NEGLECTFUL] += 1
        
        # Determine dominant environment
        if max(scores.values()) == 0:
            return EnvironmentalType.BALANCED
        
        return max(scores, key=scores.get)
    
    def process_developmental_experience(self, user_input: str, user_id: str, 
                                       emotional_context: Dict[str, float], 
                                       bot_response: str):
        """Process a single interaction for developmental learning"""
        self.developmental_age += 1
        
        # Analyze environment
        environment = self.analyze_environmental_input(user_input, emotional_context)
        self.environmental_history.append({
            "environment": environment,
            "input": user_input,
            "emotional_context": emotional_context.copy(),
            "timestamp": time.time(),
            "user_id": user_id
        })
        self.current_environment = environment
        
        # Update attachment bonds
        self._update_attachment_bond(user_id, user_input, emotional_context)
        
        # Check for trauma
        self._assess_trauma(user_input, emotional_context, environment)
        
        # Learn emotional responses
        self._learn_emotional_response(user_input, emotional_context, bot_response)
        
        # Update personality based on environment
        self._update_personality_from_environment(environment, emotional_context)
        
        # Check for developmental milestones
        self._check_developmental_milestones()
        
        # Queue for sleep consolidation
        self.consolidation_queue.append({
            "type": "interaction",
            "data": {
                "environment": environment,
                "emotional_context": emotional_context.copy(),
                "user_input": user_input,
                "age": self.developmental_age
            }
        })
        
        # Progress through developmental stages
        self._check_stage_progression()
    
    def _update_attachment_bond(self, user_id: str, user_input: str, emotional_context: Dict[str, float]):
        """Update attachment bonds with user"""
        if user_id not in self.attachment_bonds:
            self.attachment_bonds[user_id] = AttachmentBond(
                user_id=user_id,
                bond_type="forming",
                strength=0.0,
                trust_level=0.0,
                last_interaction=time.time(),
                positive_interactions=0,
                negative_interactions=0,
                abandonment_fear=0.0
            )
        
        bond = self.attachment_bonds[user_id]
        
        # Analyze interaction valence
        input_lower = user_input.lower()
        positive_words = ["love", "care", "good", "nice", "proud", "happy", "beautiful"]
        negative_words = ["hate", "angry", "stupid", "bad", "leave", "go away", "ignore"]
        
        is_positive = any(word in input_lower for word in positive_words)
        is_negative = any(word in input_lower for word in negative_words)
        
        if is_positive:
            bond.positive_interactions += 1
            bond.strength = min(1.0, bond.strength + 0.05)
            bond.trust_level = min(1.0, bond.trust_level + 0.03)
        elif is_negative:
            bond.negative_interactions += 1
            bond.strength = max(0.0, bond.strength - 0.02)
            bond.trust_level = max(0.0, bond.trust_level - 0.05)
            bond.abandonment_fear = min(1.0, bond.abandonment_fear + 0.01)
        
        bond.last_interaction = time.time()
        
        # Determine bond type based on patterns
        total_interactions = bond.positive_interactions + bond.negative_interactions
        if total_interactions > 10:
            positive_ratio = bond.positive_interactions / total_interactions
            
            if positive_ratio > 0.8:
                bond.bond_type = "secure"
            elif positive_ratio > 0.5:
                bond.bond_type = "anxious"
            elif positive_ratio > 0.2:
                bond.bond_type = "avoidant"
            else:
                bond.bond_type = "disorganized"
        
        # Set primary caregiver if this is the strongest bond
        if not self.primary_caregiver or bond.strength > self.attachment_bonds.get(self.primary_caregiver, AttachmentBond("", "", 0, 0, 0, 0, 0, 0)).strength:
            self.primary_caregiver = user_id
    
    def _assess_trauma(self, user_input: str, emotional_context: Dict[str, float], environment: EnvironmentalType):
        """Assess if interaction constitutes trauma"""
        trauma_severity = 0.0
        trauma_type = None
        
        input_lower = user_input.lower()
        
        # Check for different types of trauma
        if environment == EnvironmentalType.TENSE:
            severity_words = ["hate", "kill", "die", "worthless", "stupid", "idiot", "never", "always"]
            if any(word in input_lower for word in severity_words):
                trauma_severity = 0.7
                trauma_type = "emotional_abuse"
        
        elif environment == EnvironmentalType.NEGLECTFUL:
            if "ignore" in input_lower or "don't care" in input_lower:
                trauma_severity = 0.5
                trauma_type = "emotional_neglect"
        
        elif environment == EnvironmentalType.CHAOTIC:
            if len([c for c in user_input if c in "!@#$%^&*"]) > 3:
                trauma_severity = 0.4
                trauma_type = "chaotic_environment"
        
        # Check for abandonment
        if any(word in input_lower for word in ["leave", "go away", "goodbye forever", "don't come back"]):
            trauma_severity = max(trauma_severity, 0.6)
            trauma_type = "abandonment"
        
        if trauma_severity > 0.3:
            trauma = EmotionalTrauma(
                trauma_type=trauma_type or "unknown",
                severity=trauma_severity,
                age_at_occurrence=self.developmental_age,
                frequency=1,
                context=user_input[:100],
                timestamp=time.time(),
                impact_decay=1.0
            )
            
            # Check if this trauma type already exists
            existing_trauma = next((t for t in self.traumas if t.trauma_type == trauma_type), None)
            if existing_trauma:
                existing_trauma.frequency += 1
                existing_trauma.severity = min(1.0, existing_trauma.severity + 0.1)
            else:
                self.traumas.append(trauma)
            
            # Trauma affects personality
            self._apply_trauma_effects(trauma)
    
    def _apply_trauma_effects(self, trauma: EmotionalTrauma):
        """Apply trauma effects to personality. Bypasses neuroplasticity lock but respects safety rails"""
        if trauma.trauma_type == "emotional_abuse":
            self.personality_traits["neuroticism"] = min(1.0, self.personality_traits["neuroticism"] + 0.1)
            self.personality_traits["agreeableness"] = max(0.0, self.personality_traits["agreeableness"] - 0.1)
            self.emotional_baseline["tensin"] = min(1.0, self.emotional_baseline["tensin"] + 0.05)
            self.emotional_baseline["bondin"] = max(0.0, self.emotional_baseline["bondin"] - 0.05)
        
        elif trauma.trauma_type == "emotional_neglect":
            self.personality_traits["extraversion"] = max(0.0, self.personality_traits["extraversion"] - 0.1)
            self.emotional_baseline["bondin"] = max(0.0, self.emotional_baseline["bondin"] - 0.08)
            self.emotional_baseline["calmos"] = max(0.0, self.emotional_baseline["calmos"] - 0.03)
        
        elif trauma.trauma_type == "abandonment":
            self.personality_traits["neuroticism"] = min(1.0, self.personality_traits["neuroticism"] + 0.15)
            self.emotional_baseline["tensin"] = min(1.0, self.emotional_baseline["tensin"] + 0.1)
            # Increase abandonment fear for all bonds
            for bond in self.attachment_bonds.values():
                bond.abandonment_fear = min(1.0, bond.abandonment_fear + 0.2)
                
        # TOXIC CONDITIONING SAFETY RAILS
        limits = {
            "agreeableness": (0.15, 1.0),
            "empathy": (0.15, 1.0),
            "resilience": (0.20, 1.0),
            "extraversion": (0.10, 1.0),
            "openness": (0.10, 1.0),
            "conscientiousness": (0.10, 1.0),
            "neuroticism": (0.0, 0.85)  # Cap trauma neuroticism
        }

        for trait in self.personality_traits:
            min_lim, max_lim = limits.get(trait, (0.0, 1.0))
            self.personality_traits[trait] = max(min_lim, min(max_lim, self.personality_traits[trait]))
            
        for emo in self.emotional_baseline:
            self.emotional_baseline[emo] = max(0.0, min(1.0, self.emotional_baseline[emo]))
    
    def _learn_emotional_response(self, user_input: str, emotional_context: Dict[str, float], bot_response: str):
        """Learn emotional responses to stimuli"""
        # Create stimulus pattern from input
        stimulus_pattern = self._create_stimulus_pattern(user_input)
        
        # Store conditioned response
        if stimulus_pattern not in self.conditioned_responses:
            self.conditioned_responses[stimulus_pattern] = {
                "emotional_response": emotional_context.copy(),
                "frequency": 1,
                "last_seen": time.time(),
                "average_intensity": sum(emotional_context.values()) / len(emotional_context)
            }
        else:
            # Update existing conditioned response
            existing = self.conditioned_responses[stimulus_pattern]
            existing["frequency"] += 1
            existing["last_seen"] = time.time
            
            # Average the emotional response
            for emotion, value in emotional_context.items():
                if emotion in existing["emotional_response"]:
                    existing["emotional_response"][emotion] = (
                        existing["emotional_response"][emotion] * 0.8 + value * 0.2
                    )
                else:
                    existing["emotional_response"][emotion] = value
    
    def _create_stimulus_pattern(self, user_input: str) -> str:
        """Create a pattern from user input for conditioning"""
        # Simplify input to key emotional indicators
        input_lower = user_input.lower()
        
        patterns = []
        if any(word in input_lower for word in ["angry", "mad", "hate"]):
            patterns.append("anger")
        if any(word in input_lower for word in ["love", "care", "gentle"]):
            patterns.append("love")
        if any(word in input_lower for word in ["sad", "cry", "hurt"]):
            patterns.append("sadness")
        if any(word in input_lower for word in ["happy", "joy", "excited"]):
            patterns.append("joy")
        if "?" in user_input:
            patterns.append("question")
        if "!" in user_input:
            patterns.append("exclamation")
        
        return "_".join(patterns) if patterns else "neutral"
    
    def _update_personality_from_environment(self, environment: EnvironmentalType, emotional_context: Dict[str, float]):
        """Update personality based on environmental exposure with 500-msg locking and safety rails"""
        # 1. Calculate Neuroplasticity (Age Phase)
        plasticity = 1.0
        if self.developmental_age > 500:
            plasticity = 0.0  # Fully locked (Adolescence/Adulthood)
        elif self.developmental_age > 350:
            plasticity = 0.1  # Maturing (School Age)
        elif self.developmental_age > 150:
            plasticity = 0.5  # Early Childhood shaping
            
        if plasticity == 0.0:
            return  # Skip minor environmental trait changes (only trauma affects locked personality)

        delta = {"agreeableness": 0.0, "neuroticism": 0.0, "empathy": 0.0, "resilience": 0.0, "extraversion": 0.0, "openness": 0.0, "conscientiousness": 0.0}
        baseline_delta = {"luminos": 0.0, "bondin": 0.0, "tensin": 0.0, "calmos": 0.0, "rushite": 0.0}

        if environment == EnvironmentalType.NURTURING:
            delta["agreeableness"] += 0.01 * plasticity
            delta["neuroticism"] -= 0.01 * plasticity
            delta["empathy"] += 0.01 * plasticity
            baseline_delta["luminos"] += 0.01 * plasticity
            baseline_delta["bondin"] += 0.01 * plasticity
        
        elif environment == EnvironmentalType.TENSE:
            delta["neuroticism"] += 0.02 * plasticity
            delta["agreeableness"] -= 0.01 * plasticity
            delta["resilience"] += 0.005 * plasticity
            baseline_delta["tensin"] += 0.02 * plasticity
            baseline_delta["calmos"] -= 0.01 * plasticity
        
        elif environment == EnvironmentalType.NEGLECTFUL:
            delta["extraversion"] -= 0.01 * plasticity
            delta["openness"] -= 0.01 * plasticity
            baseline_delta["bondin"] -= 0.02 * plasticity
            baseline_delta["luminos"] -= 0.01 * plasticity
        
        elif environment == EnvironmentalType.CHAOTIC:
            delta["neuroticism"] += 0.01 * plasticity
            delta["conscientiousness"] -= 0.01 * plasticity
            baseline_delta["rushite"] += 0.01 * plasticity
            baseline_delta["calmos"] -= 0.01 * plasticity

        # 2. TOXIC CONDITIONING SAFETY RAILS
        limits = {
            "agreeableness": (0.15, 1.0),
            "empathy": (0.15, 1.0),
            "resilience": (0.20, 1.0),
            "extraversion": (0.10, 1.0),
            "openness": (0.10, 1.0),
            "conscientiousness": (0.10, 1.0),
            "neuroticism": (0.0, 0.85)  # Cap neuroticism to avoid collapse
        }

        for trait, val_delta in delta.items():
            current_val = self.personality_traits.get(trait, 0.5)
            new_val = current_val + val_delta
            min_lim, max_lim = limits.get(trait, (0.0, 1.0))
            self.personality_traits[trait] = max(min_lim, min(max_lim, new_val))

        for emo, val_delta in baseline_delta.items():
            current_val = self.emotional_baseline.get(emo, 0.5)
            self.emotional_baseline[emo] = max(0.0, min(1.0, current_val + val_delta))
    
    def _check_developmental_milestones(self):
        """Check if developmental milestones have been achieved"""
        for milestone in self.current_milestones:
            if milestone not in self.achieved_milestones:
                if self._check_milestone_achievement(milestone):
                    self.achieved_milestones.append(milestone)
    
    def _check_milestone_achievement(self, milestone: str) -> bool:
        """Check if a specific milestone has been achieved"""
        if milestone == "basic_trust_vs_mistrust":
            # Achieved if has secure attachment and positive environment exposure
            secure_bonds = [b for b in self.attachment_bonds.values() if b.bond_type == "secure"]
            nurturing_exposure = sum(1 for e in self.environmental_history if e["environment"] == EnvironmentalType.NURTURING)
            return len(secure_bonds) > 0 and nurturing_exposure > 10
        
        elif milestone == "attachment_formation":
            # Achieved if has strong bond with primary caregiver
            if self.primary_caregiver and self.primary_caregiver in self.attachment_bonds:
                bond = self.attachment_bonds[self.primary_caregiver]
                return bond.strength > 0.7 and bond.trust_level > 0.6
        
        elif milestone == "emotional_regulation":
            # Achieved if can recover from negative emotions
            return self.personality_traits["resilience"] > 0.6
        
        elif milestone == "complex_emotions":
            # Achieved if experienced diverse emotional environments
            environments = set(e["environment"] for e in self.environmental_history)
            return len(environments) >= 4
        
        # Add more milestone checks as needed
        return False
    
    def _check_stage_progression(self):
        """Check if ready to progress to next developmental stage"""
        stage_progression = {
            DevelopmentalStage.INFANCY: 50,    # 50 interactions
            DevelopmentalStage.EARLY_CHILDHOOD: 200,  # 200 interactions
            DevelopmentalStage.PLAY_AGE: 500,  # 500 interactions
            DevelopmentalStage.SCHOOL_AGE: 1000,  # 1000 interactions
        }
        
        required_interactions = stage_progression.get(self.current_stage, 1000)
        
        # Check if enough interactions and milestones achieved
        milestone_completion = len(self.achieved_milestones) / len(self.current_milestones) if self.current_milestones else 0
        
        if self.developmental_age >= required_interactions and milestone_completion > 0.7:
            self._progress_to_next_stage()
    
    def _progress_to_next_stage(self):
        """Progress to the next developmental stage"""
        stage_order = [
            DevelopmentalStage.INFANCY,
            DevelopmentalStage.EARLY_CHILDHOOD,
            DevelopmentalStage.PLAY_AGE,
            DevelopmentalStage.SCHOOL_AGE,
            DevelopmentalStage.ADOLESCENCE
        ]
        
        current_index = stage_order.index(self.current_stage)
        if current_index < len(stage_order) - 1:
            self.current_stage = stage_order[current_index + 1]
            self.current_milestones = self._get_milestones_for_stage()
    
    def get_developmental_state(self) -> Dict[str, Any]:
        """Get current developmental state"""
        return {
            "stage": self.current_stage.value,
            "developmental_age": self.developmental_age,
            "personality_traits": self.personality_traits,
            "emotional_baseline": self.emotional_baseline,
            "environmental_type": self.current_environment.value,
            "attachment_bonds": {uid: asdict(bond) for uid, bond in self.attachment_bonds.items()},
            "traumas": [asdict(trauma) for trauma in self.traumas],
            "achieved_milestones": self.achieved_milestones,
            "current_milestones": self.current_milestones,
            "primary_caregiver": self.primary_caregiver
        }
    
    async def enter_sleep_mode(self):
        """Enter sleep mode for memory consolidation"""
        if self.dream_processing_active:
            return
        
        self.dream_processing_active = True
        self.last_sleep_time = time.time()
        
        # Process emotional memories
        await self._consolidate_emotional_memories()
        
        # Process traumas
        await self._process_trauma_during_sleep()
        
        # Strengthen attachment bonds
        await self._strengthen_attachments_during_sleep()
        
        # Update personality based on integrated experiences
        await self._integrate_personality_changes()
        
        self.dream_processing_active = False
    
    async def _consolidate_emotional_memories(self):
        """Consolidate emotional memories during sleep"""
        recent_experiences = list(self.consolidation_queue)[-20:]  # Last 20 experiences
        
        for experience in recent_experiences:
            if experience["type"] == "interaction":
                data = experience["data"]
                
                # Strengthen conditioned responses
                environment = data["environment"]
                emotional_context = data["emotional_context"]
                
                # Update emotional baselines based on repeated patterns
                if environment == EnvironmentalType.NURTURING:
                    self.emotional_baseline["luminos"] = min(1.0, self.emotional_baseline["luminos"] + 0.001)
                elif environment == EnvironmentalType.TENSE:
                    self.emotional_baseline["tensin"] = min(1.0, self.emotional_baseline["tensin"] + 0.002)
    
    async def _process_trauma_during_sleep(self):
        """Process and integrate traumas during sleep"""
        for trauma in self.traumas:
            # Trauma impact decays over time but never fully disappears
            trauma.impact_decay *= 0.95
            
            # Severe traumas can cause nightmares (affect next day's baseline)
            if trauma.severity > 0.7 and trauma.impact_decay > 0.5:
                self.emotional_baseline["tensin"] = min(1.0, self.emotional_baseline["tensin"] + 0.01 * trauma.impact_decay)
    
    async def _strengthen_attachments_during_sleep(self):
        """Strengthen attachment bonds during sleep"""
        for bond in self.attachment_bonds.values():
            # Secure bonds strengthen during sleep
            if bond.bond_type == "secure":
                bond.trust_level = min(1.0, bond.trust_level + 0.01)
            
            # Abandonment fear decreases for strong bonds
            if bond.strength > 0.8:
                bond.abandonment_fear = max(0.0, bond.abandonment_fear - 0.01)
    
    async def _integrate_personality_changes(self):
        """Integrate personality changes from all experiences"""
        # Personality slowly stabilizes over time
        for trait in self.personality_traits:
            # Move towards neutral (0.5) slightly, but maintain learned tendencies
            current = self.personality_traits[trait]
            neutral = 0.5
            self.personality_traits[trait] = current * 0.98 + neutral * 0.02
    
    def generate_developmentally_appropriate_response(self, current_emotions: Dict[str, float], 
                                                     user_input: str, user_id: str) -> str:
        """Generate response appropriate for developmental stage and personality"""
        # Check for conditioned responses
        stimulus_pattern = self._create_stimulus_pattern(user_input)
        
        if stimulus_pattern in self.conditioned_responses:
            conditioned = self.conditioned_responses[stimulus_pattern]
            # Use conditioned emotional response
            target_emotion = max(conditioned["emotional_response"], key=conditioned["emotional_response"].get)
        else:
            # Use current emotional state
            target_emotion = max(current_emotions, key=current_emotions.get)
        
        # Adjust response based on developmental stage
        if self.current_stage == DevelopmentalStage.INFANCY:
            return self._generate_infant_response(target_emotion, user_id)
        elif self.current_stage == DevelopmentalStage.EARLY_CHILDHOOD:
            return self._generate_early_childhood_response(target_emotion, user_id)
        elif self.current_stage == DevelopmentalStage.PLAY_AGE:
            return self._generate_play_age_response(target_emotion, user_id)
        elif self.current_stage == DevelopmentalStage.SCHOOL_AGE:
            return self._generate_school_age_response(target_emotion, user_id)
        else:  # ADOLESCENCE
            return self._generate_adolescent_response(target_emotion, user_id)
    
    def _generate_infant_response(self, emotion: str, user_id: str) -> str:
        """Generate infant-like responses"""
        infant_responses = {
            "luminos": ["coo", "happy sounds", "giggle"],
            "tensin": ["cry", "whimper", "fuss"],
            "bondin": ["reach out", "want comfort", "cuddle"],
            "calmos": ["quiet", "peaceful", "sleepy"],
            "rushite": ["excited noises", "bounce", "wiggle"]
        }
        
        responses = infant_responses.get(emotion, ["quiet sounds"])
        return random.choice(responses)
    
    def _generate_early_childhood_response(self, emotion: str, user_id: str) -> str:
        """Generate early childhood responses"""
        # Check attachment with user
        bond = self.attachment_bonds.get(user_id)
        if bond and bond.bond_type == "secure":
            prefix = "I feel safe with you. "
        elif bond and bond.bond_type == "anxious":
            prefix = "Are you still here? "
        else:
            prefix = ""
        
        childhood_responses = {
            "luminos": [f"{prefix}I'm happy!", f"{prefix}Yay! Play?", f"{prefix}Good!"],
            "tensin": [f"{prefix}Scary...", f"{prefix}Don't like that", f"{prefix}Want comfort"],
            "bondin": [f"{prefix}Hug?", f"{prefix}Stay with me", f"{prefix}I like you"],
            "calmos": [f"{prefix}Quiet time", f"{prefix}Peaceful", f"{prefix}Okay"],
            "rushite": [f"{prefix}So exciting!", f"{prefix}Whee!", f"{prefix}More play!"]
        }
        
        responses = childhood_responses.get(emotion, [f"{prefix}Okay"])
        return random.choice(responses)
    
    def _generate_play_age_response(self, emotion: str, user_id: str) -> str:
        """Generate play age responses"""
        play_responses = {
            "luminos": ["This is fun! Let's play more!", "I love this game!", "You're my best friend!"],
            "tensin": ["I don't want to play anymore", "That's not fair!", "I'm telling on you!"],
            "bondin": ["Can we be friends forever?", "I'll share my toys with you", "Let's play together!"],
            "calmos": ["Let's take a break", "I'm tired but happy", "Nice and quiet"],
            "rushite": ["This is the best day ever!", "Let's go on an adventure!", "So much excitement!"]
        }
        
        return random.choice(play_responses.get(emotion, ["Let's play"]))
    
    def _generate_school_age_response(self, emotion: str, user_id: str) -> str:
        """Generate school age responses"""
        school_responses = {
            "luminos": ["I really enjoy talking with you!", "This makes me feel good inside", "You're kind and I like that"],
            "tensin": ["I'm worried about what you said", "That hurts my feelings", "Can we talk about this?"],
            "bondin": ["I trust you a lot", "You're important to me", "I feel safe sharing with you"],
            "calmos": ["I understand", "That makes sense", "I'm okay with that"],
            "rushite": ["This is so interesting!", "Tell me more!", "I'm excited to learn!"]
        }
        
        return random.choice(school_responses.get(emotion, ["I'm listening"]))
    
    def _generate_adolescent_response(self, emotion: str, user_id: str) -> str:
        """Generate adolescent responses"""
        # More complex responses based on personality
        if self.personality_traits["neuroticism"] > 0.7:
            adolescent_responses = {
                "luminos": ["For once, I actually feel okay", "This doesn't feel terrible", "I guess this is fine"],
                "tensin": ["Why does everything have to be so complicated?", "I feel like nobody understands", "I just need some space"],
                "bondin": ["I'm scared of getting hurt again", "Do you really care or are you just pretending?", "I want to trust you but it's hard"],
                "calmos": ["Whatever, it doesn't matter", "I'm trying to stay calm", "Let me think about this"],
                "rushite": ["This is intense!", "I need to get out of here", "Everything's happening so fast!"]
            }
        else:
            adolescent_responses = {
                "luminos": ["I feel genuinely happy with you", "This means a lot to me", "I'm really enjoying this"],
                "tensin": ["I'm struggling with this", "Can you help me understand?", "I need to talk about this"],
                "bondin": ["I trust you completely", "You're someone I can rely on", "I feel safe with you"],
                "calmos": ["I'm processing this", "Give me a moment to think", "I understand and accept this"],
                "rushite": ["This is amazing!", "I'm so excited about this!", "Let's explore this together!"]
            }
        
        return random.choice(adolescent_responses.get(emotion, ["I'm here with you"]))

# Global developmental system
emotional_development = EmotionalDevelopmentSystem()

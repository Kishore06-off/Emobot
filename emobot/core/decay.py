import math
from emobot.config.settings import DECAY_CONSTANTS

class DecaySystem:
    def __init__(self):
        # Track chronic states for emotion-specific dynamics
        self._chronic_tensin_duration = 0  # How long tensin has been high
        self._bondin_hysteresis_active = False  # Trust hysteresis flag
        
    def apply_homeostasis(self, current_state, baselines, delta_time=1.0):
        for attr in ['luminos', 'calmos', 'rushite', 'tensin', 'bondin']:
            current_val = getattr(current_state, attr)
            baseline_val = getattr(baselines, attr)
            
            # Emotion-specific decay dynamics
            k = self._get_decay_constant(attr, current_state, delta_time)
            
            # 1. Exponential Decay (Biological half-life)
            # new_val = baseline + (current - baseline) * exp(-k * delta_time)
            new_val = baseline_val + (current_val - baseline_val) * math.exp(-k * delta_time)
            
            # Apply emotion-specific modifications
            new_val = self._apply_emotion_specific_modifications(attr, new_val, current_state, baselines)
            
            setattr(current_state, attr, new_val)
        
        # Update chronic state tracking
        self._update_chronic_tracking(current_state, delta_time)
        
        current_state.clamp()
    
    def _get_decay_constant(self, emotion, current_state, delta_time):
        """Get emotion-specific decay constant with dynamic adjustments"""
        base_k = DECAY_CONSTANTS.get(emotion, 0.05)
        
        # Rushite: Fast spike, very fast decay (adrenaline)
        if emotion == "rushite":
            # Decay 3x faster than normal
            return base_k * 3.0
        
        # Tensin: Slows decay when chronically high (chronic stress)
        if emotion == "tensin":
            if current_state.tensin > 0.7:
                # Chronic stress slows decay
                self._chronic_tensin_duration += delta_time
                # Decay slows by up to 50% based on duration
                chronic_factor = min(0.5, self._chronic_tensin_duration / 300.0)  # Max at 5 minutes
                return base_k * (1.0 - chronic_factor)
            else:
                # Reset chronic tracking when tensin drops
                self._chronic_tensin_duration = max(0, self._chronic_tensin_duration - delta_time * 2)
        
        # Bondin: Hysteresis - harder to rebuild trust once broken
        if emotion == "bondin":
            if current_state.bondin < 0.3:
                self._bondin_hysteresis_active = True
            elif current_state.bondin > 0.5:
                # Hysteresis deactivates when trust is rebuilt
                self._bondin_hysteresis_active = False
            
            if self._bondin_hysteresis_active:
                # Decay 2x slower when trying to rebuild trust
                return base_k * 0.5
        
        # Luminos: Fragile - affected by other emotions
        if emotion == "luminos":
            # Decay faster when other emotions are extreme
            stress_factor = 0
            if current_state.tensin > 0.7:
                stress_factor += 0.3
            if current_state.rushite > 0.7:
                stress_factor += 0.2
            if current_state.bondin < 0.3:
                stress_factor += 0.2
            
            return base_k * (1.0 + stress_factor)
        
        return base_k
    
    def _apply_emotion_specific_modifications(self, emotion, value, current_state, baselines):
        """Apply emotion-specific modifications to decayed value"""
        
        # Calmos: Acts as buffer - high calmos dampens negative effects
        if emotion == "calmos":
            # This is handled in the interaction system, not here
            pass
        
        # Luminos: Fragility - affected by all other emotions
        if emotion == "luminos":
            # Luminos is suppressed by negative emotions
            if current_state.tensin > 0.6:
                value *= (1.0 - (current_state.tensin - 0.6) * 0.5)
            if current_state.rushite > 0.7:
                value *= 0.9  # High excitement slightly reduces joy
            if current_state.bondin < 0.4:
                value *= (0.8 + current_state.bondin)  # Low bonding reduces joy
        
        return value
    
    def _update_chronic_tracking(self, current_state, delta_time):
        """Update chronic state tracking"""
        # Track chronic tensin
        if current_state.tensin > 0.7:
            self._chronic_tensin_duration += delta_time
        else:
            self._chronic_tensin_duration = max(0, self._chronic_tensin_duration - delta_time * 2)
        
        # Track bondin hysteresis
        if current_state.bondin < 0.3:
            self._bondin_hysteresis_active = True
        elif current_state.bondin > 0.5:
            self._bondin_hysteresis_active = False
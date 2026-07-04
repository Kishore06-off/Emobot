import math
from emobot.config.settings import DECAY_CONSTANTS

class DecaySystem:
    def __init__(self):
        # We no longer use a single decay rate
        pass

    def apply_homeostasis(self, current_state, baselines, delta_time=1.0):
        for attr in ['luminos', 'calmos', 'rushite', 'tensin', 'bondin']:
            current_val = getattr(current_state, attr)
            baseline_val = getattr(baselines, attr)
            
            # 1. Exponential Decay (Biological half-life)
            # new_val = baseline + (current - baseline) * exp(-k * delta_time)
            k = DECAY_CONSTANTS.get(attr, 0.05)
            new_val = baseline_val + (current_val - baseline_val) * math.exp(-k * delta_time)
            
            setattr(current_state, attr, new_val)
        
        current_state.clamp()
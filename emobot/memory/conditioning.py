from emobot.config.settings import ADAPTATION_RATE, STRESS_MULTIPLIER, TRUE_BASELINE, TRUE_BASELINE_DECAY

class Conditioning:
    def __init__(self, long_term_memory):
        self.ltm = long_term_memory

    def update_baselines(self, current_state, delta_time=1.0):
        baselines = self.ltm.get_baselines()
        
        for attr in baselines.to_dict().keys():
            c_val = getattr(current_state, attr)
            b_val = getattr(baselines, attr)
            
            rate = ADAPTATION_RATE
            if attr == 'tensin' and c_val > 0.6:
                rate *= STRESS_MULTIPLIER
                
            # Shift baseline toward current state based on time
            new_b = b_val + (c_val - b_val) * rate * delta_time
            
            # SLOW RETURN TO TRUE NEUTRAL (Biological sanity) - the longer we run/idle, the more we heal
            new_b += (TRUE_BASELINE[attr] - new_b) * TRUE_BASELINE_DECAY * delta_time
            
            setattr(baselines, attr, new_b)
            
        baselines.clamp()
        self.ltm._save_memory()
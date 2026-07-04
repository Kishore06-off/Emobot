EMOTION_KEYS = ("luminos", "calmos", "rushite", "tensin", "bondin")


def to_display_state(state_dict):
    return {
        key: (value * 100 if key in EMOTION_KEYS and isinstance(value, (int, float)) else value)
        for key, value in state_dict.items()
    }

class LiquidState:
    def __init__(self):
        # Bounded variables (0.0 to 1.0)
        self.luminos = 0.5
        self.calmos = 0.5
        self.rushite = 0.5
        self.tensin = 0.5
        self.bondin = 0.5

    def clamp(self):
        for attr in EMOTION_KEYS:
            val = getattr(self, attr)
            setattr(self, attr, max(0.0, min(1.0, val)))

    def to_dict(self):
        return {
            'luminos': self.luminos,
            'calmos': self.calmos,
            'rushite': self.rushite,
            'tensin': self.tensin,
            'bondin': self.bondin
        }

    def to_display(self):
        return to_display_state(self.to_dict())

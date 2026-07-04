from emobot.config_validator import config_validator

# Time constants from environment
BACKGROUND_TICK_INTERVAL = int(config_validator.get_config_value("EMOBOT_TICK_INTERVAL", "5"))
SPONTANEOUS_COOLDOWN_LONELY = int(config_validator.get_config_value("EMOBOT_COOLDOWN_LONELY", "60"))
SPONTANEOUS_COOLDOWN_PANIC = int(config_validator.get_config_value("EMOBOT_COOLDOWN_PANIC", "45"))
RATE_LIMIT_MESSAGES = int(config_validator.get_config_value("EMOBOT_RATE_LIMIT_MESSAGES", "10"))
RATE_LIMIT_WINDOW = int(config_validator.get_config_value("EMOBOT_RATE_LIMIT_WINDOW", "60"))

DECAY_CONSTANTS = {
    "tensin": 0.12,   # stress fades fast
    "rushite": 0.15,  # adrenaline fades very fast
    "luminos": 0.08,  # happiness fades medium
    "calmos": 0.05,   # calmness fades slowly
    "bondin": 0.02    # bonding fades very slowly
}
ADAPTATION_RATE = 0.05
STRESS_MULTIPLIER = 1.5
MIN_STAT = 0.0
MAX_STAT = 1.0

TRUE_BASELINE = {
    "luminos": 0.5,
    "calmos": 0.5,
    "rushite": 0.5,
    "tensin": 0.5,
    "bondin": 0.5
}
TRUE_BASELINE_DECAY = 0.005 # Slow return to true neutral
NEGATION_FACTOR = 0.4
RESPONSE_THRESHOLD = 0.8
INTERACTION_STRENGTH = 0.1

# Emotion interaction matrix: if source > 0.5, apply weight * (source - 0.5) to targets
INTERACTION_MATRIX = {
    'tensin': {'bondin': -0.3, 'calmos': -0.4},
    'calmos': {'tensin': -0.3, 'rushite': -0.2},
    'rushite': {'tensin': 0.2, 'calmos': -0.3},
    'luminos': {'bondin': 0.2, 'tensin': -0.2},
    'bondin': {'calmos': 0.2, 'tensin': -0.2}
}
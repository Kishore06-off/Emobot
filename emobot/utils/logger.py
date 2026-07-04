import logging
import sys

# Import the main logger from the root level
try:
    from emobot.logger import logger
except ImportError:
    # Fallback if the import fails
    logger = logging.getLogger("emobot")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        logger.addHandler(handler)

def setup_logger():
    """Legacy logger setup - redirects to new logging system"""
    return logger

log = setup_logger()

def print_state(state_dict):
    """Print emotional state in legacy format"""
    logger.info("=== EMOTIONAL STATE ===")
    for k in ['Luminos', 'Calmos', 'Rushite', 'Tensin', 'Bondin']:
        key = k.lower()
        if key in state_dict:
            logger.info(f"{k}: {state_dict[key]:.2f}")
    logger.info("=== END STATE ===")
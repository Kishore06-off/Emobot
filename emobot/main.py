import asyncio
import os
import sys
import signal
from contextlib import asynccontextmanager

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from emobot.di_container import container, ServiceLocator
from emobot.memory_manager import memory_manager
from emobot.security_enhancements import security_validator
from emobot.logger import logger
from emobot.nlp.processor import NLPProcessor
from emobot.core.engine import EmotionEngine
from emobot.response.generator import ResponseGenerator
from emobot.utils.logger import print_state
from emobot.shutdown_manager import shutdown_manager

# Register services in DI container
from emobot.core.engine import EmotionEngine
from emobot.nlp.processor import NLPProcessor
from emobot.response.generator import ResponseGenerator
from emobot.memory_manager import MemoryManager
from emobot.security_enhancements import EnhancedSecurityValidator

container.register_singleton(EmotionEngine, EmotionEngine)
container.register_singleton(NLPProcessor, NLPProcessor)
container.register_singleton(ResponseGenerator, ResponseGenerator)
container.register_singleton(MemoryManager, lambda: memory_manager)
container.register_singleton(EnhancedSecurityValidator, lambda: security_validator)

from emobot.di_container import LoggerInterface, MemoryManagerInterface, ConfigInterface, DatabaseInterface
from emobot.config_validator import config_validator
container.register_instance(LoggerInterface, logger)
container.register_instance(MemoryManagerInterface, memory_manager)
container.register_instance(ConfigInterface, config_validator)
# Stub DatabaseInterface for now to bypass errors
class DummyDB(DatabaseInterface):
    def connect(self): return True
    def disconnect(self): pass
    def execute(self, q, p=None): return []
container.register_instance(DatabaseInterface, DummyDB())


# Global flag for graceful shutdown
shutdown_requested = False

def signal_handler(signum, frame):
    global shutdown_requested
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_requested = True

# Register signal handlers
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

async def background_loop():
    """Background loop with memory management and graceful shutdown"""
    logger = ServiceLocator.get_logger()
    memory_mgr = ServiceLocator.get_memory_manager()
    
    # Start memory monitoring
    memory_mgr.start_monitoring()
    
    try:
        while not shutdown_requested:
            await asyncio.sleep(5)  # Tick every 5 seconds
            
            # Get engine from DI container
            engine = ServiceLocator.get_emotion_engine()
            
            # Tick continuous decay silently
            state = engine.process_deltas({}, "<tick>")
            state.pop("_blended", None)
            state.pop("_proactive", None)
            
            # Check memory usage periodically
            if memory_mgr.get_memory_stats().process_memory_mb > 400:  # 400MB threshold
                logger.warning("High memory usage detected, triggering cleanup")
                memory_mgr.force_cleanup()
            
            # Active Agency: Spontaneous Triggers
            if state['bondin'] < 0.2 and state['tensin'] > 0.7:
                resp_gen = ServiceLocator.get_response_generator()
                reply = await resp_gen.generate(state, context="[Internal thought: I feel very alone and stressed right now. I should reach out to the user.]")
                logger.info(f"[Spontaneous] {reply}")
                await asyncio.sleep(60)  # Cooldown
                
            elif state['rushite'] > 0.85:
                resp_gen = ServiceLocator.get_response_generator()
                reply = await resp_gen.generate(state, context="[Internal thought: I have way too much adrenaline, I'm panicking! Say something!]")
                logger.info(f"[Spontaneous] {reply}")
                await asyncio.sleep(45)  # Cooldown
                
    except Exception as e:
        logger.error(f"Background loop error: {e}")
    finally:
        # Cleanup on shutdown
        memory_mgr.stop_monitoring()
        logger.info("Background loop stopped")

async def input_loop():
    """Input loop with security validation and error handling"""
    logger = ServiceLocator.get_logger()
    security = ServiceLocator.get_security_validator()
    
    # Get services from DI container
    engine = ServiceLocator.get_emotion_engine()
    nlp = ServiceLocator.get_nlp_processor()
    resp_gen = ServiceLocator.get_response_generator()
    
    loop = asyncio.get_event_loop()
    try:
        while not shutdown_requested:
            text = await loop.run_in_executor(None, input, "You: ")
            
            # Security validation
            is_valid, errors, threat_level = security.validate_input(text)
            if not is_valid:
                logger.warning(f"Input validation failed: {'; '.join(errors)}")
                print(f"Invalid input: {'; '.join(errors)}")
                continue
            
            if text.lower().strip() in ['quit', 'exit']:
                logger.info("User requested shutdown")
                break
                
            deltas = await nlp.process(text)
            new_state = engine.process_deltas(deltas, text)
            
            # Check episodic memory for relevant past flashbulb events
            memory_context = engine.episodic.get_relevant_memory(new_state)
            
            reply = await resp_gen.generate(new_state, context=text, episodic_memory=memory_context)
            
            logger.info(f"Reply: \"{reply}\"")
            print(f"\nReply: \"{reply}\"")
            
            # Extract blended state if present
            blended = new_state.pop("_blended", "Neutral")
            proactive = new_state.pop("_proactive", None)
            if proactive:
                logger.info(f"Proactive Action Triggered: {proactive}")
                
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Input loop error: {e}")
    finally:
        logger.info("Input loop stopped")
        print(f"[Internal State] Complex Emotion: {blended}")
        print_state(new_state)

async def main():
    """Main entry point with integrated systems"""
    logger = ServiceLocator.get_logger()
    memory_mgr = ServiceLocator.get_memory_manager()
    
    print("========================================")
    print("Welcome to Emobot Autonomous Core V3 (Enhanced Edition).")
    if not os.getenv("GROQ_API_KEY"):
        print("[WARNING] Please set GROQ_API_KEY environment variable to enable full LLM semantic brain.")
    print("(Type 'quit' to exit)")
    print("========================================\n")
    
    try:
        # Start background and input loops
        await asyncio.gather(
            background_loop(),
            input_loop()
        )
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt in main")
    except Exception as e:
        logger.error(f"Main loop error: {e}")
    finally:
        # Final cleanup
        memory_mgr.stop_monitoring()
        logger.info("Emobot shutdown complete")

if __name__ == '__main__':
    # Silence loop policy warnings on Windows
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
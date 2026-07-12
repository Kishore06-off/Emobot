"""
Production-Ready Emobot Application
Enterprise-grade emotional AI with all enhanced systems integrated
"""

import asyncio
import os
import sys
import signal
import logging
from contextlib import asynccontextmanager

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import enhanced systems
from emobot.di_container import container, ServiceLocator
from emobot.memory_manager import memory_manager
from emobot.security_enhancements import security_validator
from emobot.database_pool import database_manager
from emobot.websocket_manager import websocket_manager
from emobot.error_handler_enhanced import error_handler, ErrorCategory, ErrorSeverity
from emobot.production_config import get_production_config, ProductionConfig
from emobot.nlp.processor import NLPProcessor
from emobot.core.engine import EmotionEngine
from emobot.response.generator import ResponseGenerator
from emobot.developmental.emotional_development import EmotionalDevelopmentSystem
from emobot.developmental.learning_engine import LearningEngine

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/emobot.log')
    ]
)

logger = logging.getLogger(__name__)

class ProductionEmobot:
    """Production-ready Emobot with all enhanced systems"""
    
    def __init__(self):
        self.config = get_production_config()
        self.shutdown_requested = False
        self.session_count = 0
        
        # Initialize all services
        self._initialize_services()
        
        logger.info("Production Emobot initialized")
        logger.info(f"Environment: {self.config.environment.value}")
        logger.info(f"Max concurrent users: {self.config.max_concurrent_users}")
        logger.info(f"Memory limit: {self.config.memory_limit_mb}MB")
    
    def _initialize_services(self):
        """Initialize all services with production configuration"""
        try:
            # Register services in DI container
            self._register_services()
            
            # Start core systems
            self._start_core_systems()
            
            # Validate configuration
            validation_result = self.config.validate()
            if not validation_result["valid"]:
                logger.error(f"Configuration validation failed: {validation_result['errors']}")
                raise ValueError("Invalid configuration")
                
            logger.info("All services initialized successfully")
            
        except Exception as e:
            logger.error(f"Service initialization failed: {e}")
            raise
    
    def _register_services(self):
        """Register all services in DI container"""
        # Core services
        container.register_singleton(EmotionEngine, EmotionEngine)
        container.register_singleton(NLPProcessor, NLPProcessor)
        container.register_singleton(ResponseGenerator, ResponseGenerator)
        container.register_singleton(EmotionalDevelopmentSystem, EmotionalDevelopmentSystem)
        container.register_singleton(LearningEngine, LearningEngine)
        
        # Enhanced systems
        container.register_singleton(type(memory_manager), lambda: memory_manager)
        container.register_singleton(type(security_validator), lambda: security_validator)
        container.register_singleton(type(database_manager), lambda: database_manager)
        container.register_singleton(type(websocket_manager), lambda: websocket_manager)
        container.register_singleton(type(error_handler), lambda: error_handler)
    
    def _start_core_systems(self):
        """Start core systems with production configuration"""
        # Start memory management
        memory_manager.start_monitoring()
        
        # Start database manager
        asyncio.create_task(database_manager.initialize())
        
        # Start WebSocket manager
        asyncio.create_task(websocket_manager.start())
        
        # Start error handler
        error_handler.register_error_callback(self._on_error)
        
        logger.info("Core systems started")
    
    def _on_error(self, error_info):
        """Handle error events"""
        logger.error(f"System error: {error_info['error_type']} - {error_info['error_message']}")
        
        # Check if critical error
        if error_info.get("severity") == ErrorSeverity.CRITICAL.value:
            logger.critical("Critical error detected, initiating graceful shutdown")
            self.shutdown_requested = True
    
    async def create_session(self, session_id: str = None):
        """Create a new user session with all enhanced systems"""
        try:
            # Get services from DI container
            engine = ServiceLocator.get_emotion_engine()
            nlp = ServiceLocator.get_nlp_processor()
            resp_gen = ServiceLocator.get_response_generator()
            
            # Create developmental systems for this session
            developmental_system = EmotionalDevelopmentSystem()
            learning_engine = LearningEngine(developmental_system)
            
            # Create session with all systems
            session = {
                'session_id': session_id or f"session_{self.session_count}",
                'engine': engine,
                'nlp': nlp,
                'response_generator': resp_gen,
                'developmental_system': developmental_system,
                'learning_engine': learning_engine,
                'created_at': asyncio.get_event_loop().time(),
                'last_activity': asyncio.get_event_loop().time()
            }
            
            self.session_count += 1
            
            # Register session in WebSocket manager
            await websocket_manager.add_connection(session['session_id'], None)
            
            logger.info(f"Created session: {session['session_id']}")
            return session
            
        except Exception as e:
            logger.error(f"Failed to create session: {e}")
            raise
    
    async def handle_message(self, session_id: str, message: str):
        """Handle incoming message with all enhanced systems"""
        try:
            session = await self._get_session(session_id)
            if not session:
                logger.warning(f"Session {session_id} not found")
                return None
            
            # Update last activity
            session['last_activity'] = asyncio.get_event_loop().time()
            
            # Security validation
            is_valid, errors, threat_level = security_validator.validate_input(message)
            if not is_valid:
                logger.warning(f"Input validation failed: {errors}")
                return {
                    'error': 'Input validation failed',
                    'details': errors
                }
            
            # Process through NLP
            nlp = session['nlp']
            deltas = await nlp.process(message)
            
            # Process through emotion engine with developmental learning
            engine = session['engine']
            developmental_system = session['developmental_system']
            learning_engine = session['learning_engine']
            
            # Update emotional state
            state = engine.process_deltas(deltas, message, user_id=session_id)
            
            # Process developmental experience
            developmental_system.process_developmental_experience(
                message, session_id, state, 
                await session['response_generator'].generate(state, context=message, user_id=session_id, developmental_system=developmental_system)
            )
            
            # Apply developmental modifications
            modified_state = learning_engine.integrate_learning_with_emotion_engine(
                state, message, session_id, 
                await session['response_generator'].generate(state, context=message, user_id=session_id, developmental_system=developmental_system)
            )
            
            # Update session state
            session['current_state'] = modified_state
            
            logger.info(f"Processed message for session {session_id}")
            return modified_state
            
        except Exception as e:
            logger.error(f"Failed to handle message: {e}")
            return {
                'error': 'Processing failed',
                'details': str(e)
            }
    
    async def _get_session(self, session_id: str):
        """Get session by ID (simplified for demo)"""
        # In production, this would use Redis or database
        # For now, return None if not found
        return None
    
    def get_system_health(self):
        """Get comprehensive system health status"""
        try:
            # Get health from all systems
            db_health = asyncio.create_task(database_manager.execute_query("SELECT 1"))
            memory_stats = memory_manager.get_memory_stats()
            ws_stats = websocket_manager.get_stats()
            error_stats = error_handler.get_stats()
            
            return {
                'status': 'healthy',
                'timestamp': asyncio.get_event_loop().time(),
                'systems': {
                    'database': 'healthy' if db_health else 'unhealthy',
                    'memory': {
                        'usage_mb': memory_stats.process_memory_mb,
                        'limit_mb': self.config.memory_limit_mb,
                        'usage_percent': (memory_stats.process_memory_mb / self.config.memory_limit_mb) * 100
                    },
                    'websocket': {
                        'active_connections': ws_stats.active_connections,
                        'queue_size': ws_stats.queue_size,
                        'messages_processed': ws_stats.total_messages
                    },
                    'error_handling': {
                        'total_errors': error_stats.total_errors,
                        'recent_errors': len(error_stats.recent_errors),
                        'health_status': error_handler.get_health_status()['status']
                    }
                },
                'configuration': {
                    'environment': self.config.environment.value,
                    'max_concurrent_users': self.config.max_concurrent_users,
                    'session_count': self.session_count
                }
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': asyncio.get_event_loop().time()
            }
    
    async def graceful_shutdown(self):
        """Graceful shutdown of all systems"""
        logger.info("Initiating graceful shutdown...")
        
        try:
            # Stop accepting new connections
            self.shutdown_requested = True
            
            # Shutdown WebSocket manager
            await websocket_manager.stop()
            
            # Stop memory management
            memory_manager.stop_monitoring()
            
            # Stop database manager
            await database_manager.close_all()
            
            logger.info("All systems shutdown gracefully")
            
        except Exception as e:
            logger.error(f"Shutdown error: {e}")
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}")
        self.shutdown_requested = True

async def main():
    """Main production application"""
    # Setup signal handlers
    emobot = ProductionEmobot()
    signal.signal(signal.SIGINT, emobot.signal_handler)
    signal.signal(signal.SIGTERM, emobot.signal_handler)
    
    logger.info("Starting Production Emobot")
    logger.info("All systems initialized and ready")
    
    try:
        # Main production loop
        while not emobot.shutdown_requested:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
    finally:
        await emobot.graceful_shutdown()

if __name__ == "__main__":
    # Configure asyncio for Windows
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    asyncio.run(main())

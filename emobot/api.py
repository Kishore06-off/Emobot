import asyncio
import json
import os
import sys
import time
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from emobot.di_container import container, ServiceLocator
from emobot.memory_manager import memory_manager
from emobot.security_enhancements import security_validator
from emobot.logger import logger
from emobot.session_manager import session_manager, UserSession
from emobot.config_validator import validate_and_print
from emobot.config.settings import (BACKGROUND_TICK_INTERVAL, SPONTANEOUS_COOLDOWN_LONELY, 
                           SPONTANEOUS_COOLDOWN_PANIC, RATE_LIMIT_MESSAGES, RATE_LIMIT_WINDOW)
from emobot.nlp.processor import NLPProcessor
from emobot.core.engine import EmotionEngine
from emobot.response.generator import ResponseGenerator
from emobot.core.liquids import to_display_state, EMOTION_KEYS

# Register services in DI container
from emobot.session_manager import SessionManager
from emobot.config_validator import ConfigValidator

container.register_singleton(SessionManager, lambda: session_manager)
container.register_singleton(ConfigValidator, lambda: validate_and_print)

# Validate configuration before starting
validate_and_print()

# Track server start time
start_time = time.time()

app = FastAPI(title="Emobot API Bridge")

# Configure CORS properly
allowed_origins = [
    "http://localhost:3000",
    "http://localhost:5173", 
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# Rate limiting setup
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Session-based architecture - no more global state
# Each user gets their own isolated emobot instance

# Event to ensure Engine routing logic is booted
is_ready = asyncio.Event()

# WebSocket connection manager with session support
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}  # session_id -> websocket
        self.message_timestamps: dict[str, list[float]] = defaultdict(list)  # Rate limiting per connection
        self.spontaneous_cooldowns: dict[str, dict[str, float]] = defaultdict(dict)

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        
        # Get user session and send initial state
        session = session_manager.get_session(session_id)
        if session:
            state = to_display_state(session.engine.state.to_dict())
            await self.send_to_session(session_id, {"type": "state", "payload": state})
            await self.send_to_session(session_id, {"type": "log", "payload": "System connected. Emobot is online."})
        
        return session_id

    async def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        
        if session_id in self.message_timestamps:
            del self.message_timestamps[session_id]
        
        # Clean up the session
        await session_manager.remove_session(session_id)

    async def send_to_session(self, session_id: str, message: dict):
        """Send message to specific session with error handling"""
        if session_id not in self.active_connections:
            return False
        
        try:
            await self.active_connections[session_id].send_json(message)
            return True
        except Exception as e:
            # Connection is dead, clean it up
            await self.disconnect(session_id)
            return False

    async def broadcast_to_session(self, session_id: str, message: dict):
        """Broadcast to a specific session only"""
        await self.send_to_session(session_id, message)
    
    def check_rate_limit(self, session_id: str, limit: int = None, window: int = None) -> bool:
        """Check if session exceeds rate limit"""
        limit = limit or RATE_LIMIT_MESSAGES
        window = window or RATE_LIMIT_WINDOW
        
        now = time.time()
        timestamps = self.message_timestamps[session_id]
        
        # Remove old timestamps outside window
        timestamps[:] = [t for t in timestamps if now - t < window]
        
        if len(timestamps) >= limit:
            return False
        
        timestamps.append(now)
        return True

manager = ConnectionManager()

# Background loop for session-based spontaneous triggers
async def background_loop():
    while True:
        await asyncio.sleep(BACKGROUND_TICK_INTERVAL)  # Use configurable tick interval
        
        # Process all active sessions
        active_sessions = list(session_manager.sessions.values())
        for session in active_sessions:
            try:
                # Use lock to prevent race conditions with WebSocket handler
                if hasattr(session.engine, '_lock'):
                    async with session.engine._lock:
                        # Perform background emotional decay
                        state = session.engine.process_deltas({}, "<tick>")
                        cooldowns = manager.spontaneous_cooldowns[session.session_id]
                        now = time.time()
                        
                        # Check thresholds for spontaneous events
                        if state['bondin'] < 0.2 and state['tensin'] > 0.7 and now - cooldowns.get("lonely", 0.0) >= SPONTANEOUS_COOLDOWN_LONELY:
                            await manager.broadcast_to_session(session.session_id, {"type": "log", "payload": "Spontaneous trigger threshold hit: Lonely & Stressed"})
                            reply = await session.response_gen.generate(
                                state, 
                                context="[Internal thought: I feel very alone and stressed right now. I should reach out to the user.]",
                                user_id=session.session_id,
                                developmental_system=session.engine.developmental_system
                            )
                            await manager.broadcast_to_session(session.session_id, {"type": "chat", "payload": {"sender": "bot", "text": reply}})
                            cooldowns["lonely"] = now
                            
                        elif state['rushite'] > 0.85 and now - cooldowns.get("panic", 0.0) >= SPONTANEOUS_COOLDOWN_PANIC:
                            await manager.broadcast_to_session(session.session_id, {"type": "log", "payload": "Spontaneous trigger threshold hit: Panic (Rushite)"})
                            reply = await session.response_gen.generate(
                                state, 
                                context="[Internal thought: I have way too much adrenaline, I'm panicking! Say something!]",
                                user_id=session.session_id,
                                developmental_system=session.engine.developmental_system
                            )
                            await manager.broadcast_to_session(session.session_id, {"type": "chat", "payload": {"sender": "bot", "text": reply}})
                            cooldowns["panic"] = now
                        
                        # Send updated state to user if connected
                        await manager.broadcast_to_session(session.session_id, {"type": "state", "payload": to_display_state(state)})
                        
            except Exception as e:
                print(f"Error processing session {session.session_id}: {e}")


# Start the background loop on FastAPI startup
@app.on_event("startup")
async def startup_event():
    is_ready.set()
    asyncio.create_task(background_loop())

@app.get("/api/state")
@limiter.limit("30/minute")
async def get_state(request: Request, session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return to_display_state(session.engine.state.to_dict())

@app.get("/api/traits")
@limiter.limit("30/minute")
async def get_traits(request: Request, session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return getattr(session.engine, 'traits', {})

@app.get("/api/episodes")
@limiter.limit("30/minute")
async def get_episodes(request: Request, session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.engine.episodic.episodes[-20:]  # Return last 20 for dashboard

@app.post("/api/session/create")
@limiter.limit("10/minute")
async def create_session(request: Request, personality: str = "default"):
    """Create a new user session"""
    session = session_manager.create_session(personality_seed=personality)
    return {
        "session_id": session.session_id, 
        "personality": personality,
        "created_at": session.created_at
    }

@app.get("/api/session/{session_id}/stats")
@limiter.limit("30/minute")
async def get_session_stats(request: Request, session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session_id": session_id,
        "created_at": session.created_at,
        "last_activity": session.last_activity,
        "personality": getattr(session.engine, 'personality_seed', 'default')
    }

@app.get("/api/health")
@limiter.limit("60/minute")
async def health_check(request: Request):
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "version": "3.0.0"
    }

@app.get("/api/health/detailed")
@limiter.limit("30/minute")
async def detailed_health_check(request: Request):
    """Detailed health check with system status"""
    try:
        # Check session manager
        session_stats = session_manager.get_session_stats()
        
        # Check database connectivity
        db_status = "healthy"
        try:
            # Try to access a session's episodic memory
            if session_stats["total_sessions"] > 0:
                first_session = list(session_manager.sessions.values())[0]
                if hasattr(first_session.engine, 'episodic'):
                    # Simple DB connectivity test
                    episodes = first_session.engine.episodic.episodes[:1]
        except Exception as e:
            db_status = f"unhealthy: {str(e)}"
        
        # Check Groq API connectivity
        api_status = "healthy"
        if session_stats["total_sessions"] > 0:
            first_session = list(session_manager.sessions.values())[0]
            api_status = "configured" if first_session.response_gen.client else "missing_key"
        
        return {
            "status": "healthy",
            "timestamp": time.time(),
            "version": "3.0.0",
            "components": {
                "session_manager": {
                    "status": "healthy",
                    "active_sessions": session_stats["total_sessions"]
                },
                "database": {
                    "status": db_status
                },
                "groq_api": {
                    "status": api_status
                }
            },
            "uptime": time.time() - start_time if 'start_time' in globals() else 0
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": time.time(),
            "error": str(e)
        }

@app.get("/api/developmental/{session_id}/state")
@limiter.limit("30/minute")
async def get_developmental_state(request: Request, session_id: str):
    """Get developmental learning state for a session"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    dev_state = session.engine.developmental_system.get_developmental_state()
    learning_insights = session.engine.learning_engine.get_learning_insights()
    
    return {
        "developmental_state": dev_state,
        "learning_insights": learning_insights
    }

@app.post("/api/developmental/{session_id}/sleep")
@limiter.limit("10/minute")
async def trigger_sleep_cycle(request: Request, session_id: str):
    """Trigger sleep cycle for memory consolidation"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    await session.engine.developmental_system.enter_sleep_mode()
    
    return {"message": "Sleep cycle completed", "timestamp": time.time()}

@app.get("/api/developmental/{session_id}/attachments")
@limiter.limit("30/minute")
async def get_attachment_bonds(request: Request, session_id: str):
    """Get attachment bonds for a session"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    dev_state = session.engine.developmental_system.get_developmental_state()
    
    return {
        "attachment_bonds": dev_state["attachment_bonds"],
        "primary_caregiver": dev_state["primary_caregiver"],
        "bond_count": len(dev_state["attachment_bonds"])
    }

@app.get("/api/developmental/{session_id}/traumas")
@limiter.limit("30/minute")
async def get_trauma_history(request: Request, session_id: str):
    """Get trauma history for a session"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    dev_state = session.engine.developmental_system.get_developmental_state()
    
    return {
        "traumas": dev_state["traumas"],
        "trauma_count": len(dev_state["traumas"]),
        "total_impact": sum(t["severity"] * t["impact_decay"] for t in dev_state["traumas"])
    }

@app.get("/api/developmental/{session_id}/personality")
@limiter.limit("30/minute")
async def get_personality_traits(request: Request, session_id: str):
    """Get personality traits for a session"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    dev_state = session.engine.developmental_system.get_developmental_state()
    
    return {
        "personality_traits": dev_state["personality_traits"],
        "emotional_baseline": dev_state["emotional_baseline"],
        "developmental_stage": dev_state["stage"],
        "developmental_age": dev_state["developmental_age"]
    }

@app.get("/api/stats")
@limiter.limit("30/minute")
async def get_system_stats(request: Request):
    """Get system-wide statistics"""
    return session_manager.get_session_stats()


@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket, session_id: str = None):
    await is_ready.wait()  # Wait for the Engine to be fully initialized
    
    # Create session if none provided
    if not session_id:
        session = session_manager.create_session()
        session_id = session.session_id
    else:
        session = session_manager.get_session(session_id)
        if not session:
            await websocket.close(code=4004, reason="Invalid session ID")
            return
    
    await manager.connect(websocket, session_id)
    
    try:
        while True:
            data_str = await websocket.receive_text()
            
            # Rate limiting check
            if not manager.check_rate_limit(session_id):
                await manager.send_to_session(session_id, {
                    "type": "error", 
                    "payload": "Rate limit exceeded. Please wait before sending more messages."
                })
                continue
            
            # Input validation
            try:
                data = json.loads(data_str)
            except json.JSONDecodeError:
                await manager.send_to_session(session_id, {
                    "type": "error", 
                    "payload": "Invalid JSON format"
                })
                continue
            
            # Validate message structure
            if not isinstance(data, dict) or "type" not in data:
                await manager.send_to_session(session_id, {
                    "type": "error", 
                    "payload": "Message must have 'type' field"
                })
                continue
            
            if data.get("type") == "chat":
                user_text = data.get("text", "")
                
                # Validate text input
                if not isinstance(user_text, str):
                    await manager.send_to_session(session_id, {
                        "type": "error", 
                        "payload": "Text must be a string"
                    })
                    continue
                
                # Length validation
                if len(user_text.strip()) == 0:
                    await manager.send_to_session(session_id, {
                        "type": "error", 
                        "payload": "Message cannot be empty"
                    })
                    continue
                
                if len(user_text) > 1000:  # Prevent extremely long messages
                    await manager.send_to_session(session_id, {
                        "type": "error", 
                        "payload": "Message too long (max 1000 characters)"
                    })
                    continue
                
                await manager.broadcast_to_session(session_id, {"type": "log", "payload": f"Processing user input: '{user_text[:15]}...'"})
                
                # Process with session-specific components
                try:
                    # Get current state for state-aware NLP
                    current_state = session.engine.state.to_dict()
                    
                    # 1. NLP processes deltas with current state awareness
                    deltas = await session.nlp.process(user_text, current_state=current_state)
                    
                    # 2. Engine updates liquid state (with user_id for developmental learning)
                    new_state = session.engine.process_deltas(deltas, user_text, user_id=session_id)
                    
                    # Broadcast updated state IMMEDIATELY (so animations play)
                    await manager.broadcast_to_session(session_id, {"type": "state", "payload": to_display_state(new_state)})
                    
                    # Fetch long-term and episodic context
                    ltm_context = session.engine.ltm.get_relevant_context(new_state, user_text) or ""
                    memory_event = session.engine.episodic.get_relevant_memory(new_state) or ""
                    
                    # 3. Response Generation (with user_id for developmental responses)
                    reply = await session.response_gen.generate(
                        new_state, 
                        context=f"{ltm_context} {user_text}".strip(), 
                        episodic_memory=memory_event if memory_event else None, 
                        user_id=session_id,
                        developmental_system=session.engine.developmental_system
                    )
                    
                    # Broadcast bot message
                    await manager.broadcast_to_session(session_id, {
                        "type": "chat", 
                        "payload": {
                            "sender": "bot", 
                            "text": reply,
                            "emotion": max(EMOTION_KEYS, key=lambda emotion: new_state.get(emotion, 0.0)) # pick highest for ui shadow
                        }
                    })
                    
                except Exception as e:
                    await manager.send_to_session(session_id, {
                        "type": "error", 
                        "payload": "Error processing message"
                    })
                    continue
                    
            else:
                await manager.send_to_session(session_id, {
                    "type": "error", 
                    "payload": f"Unsupported message type: {data.get('type')}"
                })

    except WebSocketDisconnect:
        await manager.disconnect(session_id)
    except Exception as e:
        print(f"WebSocket error for session {session_id}: {e}")
        await manager.disconnect(session_id)

if __name__ == "__main__":
    import uvicorn
    # Run the server on port 8000
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)


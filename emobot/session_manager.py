import asyncio
import time
import uuid
from typing import Dict, Optional
from dataclasses import dataclass
from emobot.core.engine import EmotionEngine
from emobot.nlp.processor import NLPProcessor
from emobot.response.generator import ResponseGenerator

@dataclass
class UserSession:
    """Container for a single user's emobot session"""
    session_id: str
    created_at: float
    last_activity: float
    engine: EmotionEngine
    nlp: NLPProcessor
    response_gen: ResponseGenerator
    websocket: Optional[object] = None  # WebSocket connection
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = time.time()

class SessionManager:
    """Manages multiple user sessions with cleanup and resource management"""
    
    def __init__(self, session_timeout: int = 3600):
        self.sessions: Dict[str, UserSession] = {}
        self.session_timeout = session_timeout  # 1 hour default
        self._cleanup_task = None
        self._running = False
    
    async def start_cleanup_task(self):
        """Start background cleanup of inactive sessions"""
        self._running = True
        self._cleanup_task = asyncio.create_task(self._cleanup_inactive_sessions())
    
    async def stop_cleanup_task(self):
        """Stop background cleanup task"""
        self._running = False
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
    
    async def _cleanup_inactive_sessions(self):
        """Background task to clean up inactive sessions"""
        while self._running:
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                current_time = time.time()
                inactive_sessions = [
                    session_id for session_id, session in self.sessions.items()
                    if current_time - session.last_activity > self.session_timeout
                ]
                
                for session_id in inactive_sessions:
                    await self.remove_session(session_id)
                    print(f"Cleaned up inactive session: {session_id}")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in session cleanup: {e}")
    
    def create_session(self, personality_seed: str = "default") -> UserSession:
        """Create a new user session"""
        session_id = str(uuid.uuid4())
        current_time = time.time()
        
        session = UserSession(
            session_id=session_id,
            created_at=current_time,
            last_activity=current_time,
            engine=EmotionEngine(personality_seed=personality_seed, session_id=session_id),
            nlp=NLPProcessor(),
            response_gen=ResponseGenerator()
        )
        
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[UserSession]:
        """Get an existing session by ID"""
        session = self.sessions.get(session_id)
        if session:
            session.update_activity()
        return session
    
    async def remove_session(self, session_id: str) -> bool:
        """Remove a session and clean up its resources"""
        session = self.sessions.pop(session_id, None)
        if session:
            # Clean up any resources (close database connections, etc.)
            if hasattr(session.engine, 'episodic') and hasattr(session.engine.episodic, 'conn'):
                try:
                    session.engine.episodic.conn.close()
                except:
                    pass
            return True
        return False
    
    def get_active_session_count(self) -> int:
        """Get number of active sessions"""
        return len(self.sessions)
    
    def get_session_stats(self) -> Dict:
        """Get statistics about active sessions"""
        current_time = time.time()
        stats = {
            "total_sessions": len(self.sessions),
            "sessions": []
        }
        
        for session_id, session in self.sessions.items():
            age = current_time - session.created_at
            idle_time = current_time - session.last_activity
            
            stats["sessions"].append({
                "session_id": session_id,
                "age_seconds": int(age),
                "idle_seconds": int(idle_time),
                "personality": session.engine.personality_seed if hasattr(session.engine, 'personality_seed') else "default"
            })
        
        return stats

# Global session manager instance
session_manager = SessionManager()

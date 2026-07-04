import asyncio
import json
import time
from typing import Dict, Any
from emobot.core.liquids import EMOTION_KEYS

class InteractionService:
    """
    Application Service handling the main business logic flow:
    Receive Input -> NLP Processing -> Delta Calculations -> Engine Update -> Groq LLM Response -> Save to Memory
    """

    def __init__(self, session_manager):
        self.session_manager = session_manager

    async def process_user_input(self, session_id: str, user_text: str) -> Dict[str, Any]:
        """Process incoming user text through the entire Emobot pipeline."""
        session = self.session_manager.get_session(session_id)
        if not session:
            raise ValueError("Session not found")

        # 1. NLP processes deltas
        deltas = await session.nlp.process(user_text)

        # 2. Engine updates liquid state (with user_id for developmental learning)
        new_state = session.engine.process_deltas(deltas, user_text, user_id=session_id)

        # Fetch long-term episodic context
        memory_event = session.engine.episodic.get_relevant_memory(new_state)
        history_context = memory_event if memory_event else ""
        combined_context = f"{history_context} {user_text}".strip()

        # 3. Response Generation
        reply = await session.response_gen.generate(new_state, context=combined_context, user_id=session_id)

        dominant_emotion = max(EMOTION_KEYS, key=lambda emotion: new_state.get(emotion, 0.0))

        return {
            "state": new_state,
            "reply": reply,
            "dominant_emotion": dominant_emotion
        }

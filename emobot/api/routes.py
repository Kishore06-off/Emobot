from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Depends
from emobot.session_manager import session_manager
from emobot.services.interaction_service import InteractionService
from emobot.core.liquids import to_display_state
import json
import asyncio

router = APIRouter()

# Dependency
def get_interaction_service():
    return InteractionService(session_manager)

# WebSocket manager logic should ideally be abstracted too, but keeping it brief here
active_connections: dict[str, WebSocket] = {}

async def send_to_session(session_id: str, message: dict):
    if session_id in active_connections:
        try:
            await active_connections[session_id].send_json(message)
        except:
            del active_connections[session_id]
            await session_manager.remove_session(session_id)

@router.get("/state")
async def get_state(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return to_display_state(session.engine.state.to_dict())

@router.get("/traits")
async def get_traits(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return getattr(session.engine, 'traits', {})

@router.get("/episodes")
async def get_episodes(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.engine.episodic.episodes[-20:]

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str, interaction_service: InteractionService = Depends(get_interaction_service)):
    await websocket.accept()
    active_connections[session_id] = websocket
    
    session = session_manager.get_session(session_id)
    if not session:
        await websocket.close(code=1008)
        return

    try:
        # Initial state payload
        state = to_display_state(session.engine.state.to_dict())
        await websocket.send_json({"type": "state", "payload": state})
        await websocket.send_json({"type": "log", "payload": "System connected. Emobot is online."})

        while True:
            data_str = await websocket.receive_text()
            try:
                data = json.loads(data_str)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "payload": "Invalid JSON format"})
                continue
                
            if data.get("type") == "chat":
                user_text = data.get("text", "")
                if not isinstance(user_text, str) or not user_text.strip():
                    await websocket.send_json({"type": "error", "payload": "Invalid or empty text"})
                    continue
                if len(user_text) > 1000:
                    await websocket.send_json({"type": "error", "payload": "Message too long"})
                    continue

                await websocket.send_json({"type": "log", "payload": f"Processing user input: '{user_text[:15]}...'"})

                try:
                    # Leverage the new application service layer
                    result = await interaction_service.process_user_input(session_id, user_text)
                    
                    # Send state
                    await websocket.send_json({"type": "state", "payload": to_display_state(result["state"])})
                    # Send reply
                    await websocket.send_json({
                        "type": "chat", 
                        "payload": {
                            "sender": "bot", 
                            "text": result["reply"],
                            "emotion": result["dominant_emotion"]
                        }
                    })
                except Exception as e:
                    print(f"Pipeline error: {e}")
                    await websocket.send_json({"type": "error", "payload": f"Error processing message: {str(e)}"})
    except WebSocketDisconnect:
        if session_id in active_connections:
            del active_connections[session_id]
        await session_manager.remove_session(session_id)
    except Exception as e:
        print(f"WebSocket error for session {session_id}: {e}")
        if session_id in active_connections:
            del active_connections[session_id]
        await session_manager.remove_session(session_id)

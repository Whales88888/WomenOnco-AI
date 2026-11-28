import uuid
from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List

# In‑memory store of rooms: room_id -> list of websockets
_rooms: Dict[str, List[WebSocket]] = {}

async def get_or_create_room(patient_id: int) -> str:
    """Generate a new UUID room for the given patient.
    In a real implementation you would persist this mapping.
    """
    room_id = str(uuid.uuid4())
    _rooms[room_id] = []
    return room_id

async def join_room(room_id: str, ws: WebSocket):
    await ws.accept()
    if room_id not in _rooms:
        _rooms[room_id] = []
    _rooms[room_id].append(ws)

async def broadcast(room_id: str, message: dict):
    """Forward a signaling message to all participants in the same room."""
    for client in list(_rooms.get(room_id, [])):
        try:
            await client.send_json(message)
        except WebSocketDisconnect:
            _rooms[room_id].remove(client)
    if not _rooms.get(room_id):
        _rooms.pop(room_id, None)

async def leave_room(room_id: str, ws: WebSocket):
    if room_id in _rooms and ws in _rooms[room_id]:
        _rooms[room_id].remove(ws)
        if not _rooms[room_id]:
            del _rooms[room_id]

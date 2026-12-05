from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from upfitops_api.live import manager

router = APIRouter()


@router.websocket("/ws/board")
async def board_feed(websocket: WebSocket) -> None:
    """Pushes a LiveMessage to every open board after each change.

    Open to everyone, like GET /api/board. Clients send "ping" now and then so
    proxies don't close an idle connection; anything they send is ignored.
    """
    if not await manager.connect(websocket):
        return
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)

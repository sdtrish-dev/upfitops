"""Live board updates: every open board keeps a websocket, and every change is
pushed to all of them.

The connections live in this process's memory, which works because the API
runs as a single instance. With several instances, a change on one wouldn't
reach boards connected to another, and this would need a shared channel such
as Postgres LISTEN/NOTIFY or Redis pub/sub.
"""

import logging
from typing import Annotated, Literal

from fastapi import BackgroundTasks, Depends, Header, WebSocket
from pydantic import BaseModel

from upfitops_api.enums import Role
from upfitops_api.models import BuildOrder
from upfitops_api.schemas import OrderRead

log = logging.getLogger(__name__)

# A cheap guard against someone opening thousands of sockets on the free tier.
MAX_CONNECTIONS = 200

ChangeType = Literal["order_created", "order_moved", "order_updated"]


class LiveMessage(BaseModel):
    """What every open board receives after a change."""

    type: ChangeType
    order: OrderRead
    actor_role: Role
    # The browser tab that made the change, so it can skip announcing its own work.
    client_id: str | None


class BoardReset(BaseModel):
    """Sent after the nightly reset: every build was replaced, so reload everything."""

    type: Literal["board_reset"] = "board_reset"


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> bool:
        if len(self.connections) >= MAX_CONNECTIONS:
            # 1013: "try again later".
            await websocket.close(code=1013)
            return False
        await websocket.accept()
        self.connections.add(websocket)
        return True

    def disconnect(self, websocket: WebSocket) -> None:
        self.connections.discard(websocket)

    async def broadcast(self, message: LiveMessage | BoardReset) -> None:
        payload = message.model_dump(mode="json")
        # Copy first: a failed send removes the socket from the set mid-loop.
        for websocket in list(self.connections):
            try:
                await websocket.send_json(payload)
            except Exception:
                log.info("Dropping a board that stopped listening")
                self.disconnect(websocket)


manager = ConnectionManager()


class Notifier:
    """Queues a broadcast to run after the response has been sent, so a slow or
    dead socket never delays the person who made the change."""

    def __init__(self, background_tasks: BackgroundTasks, client_id: str | None) -> None:
        self._tasks = background_tasks
        self._client_id = client_id

    def order_changed(self, change: ChangeType, order: BuildOrder, actor_role: Role) -> None:
        message = LiveMessage(
            type=change,
            order=OrderRead.model_validate(order),
            actor_role=actor_role,
            client_id=self._client_id,
        )
        self._tasks.add_task(manager.broadcast, message)


def get_notifier(
    background_tasks: BackgroundTasks,
    x_client_id: Annotated[str | None, Header(max_length=64)] = None,
) -> Notifier:
    return Notifier(background_tasks, x_client_id)


NotifierDep = Annotated[Notifier, Depends(get_notifier)]

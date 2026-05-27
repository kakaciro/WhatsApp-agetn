import logging
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class AgentConnection:
    def __init__(self, ws: WebSocket, agent_id: str | None = None):
        self.ws = ws
        self.agent_id = agent_id or "anonymous"
        self.subscriptions: set[str] = set()


class ConnectionManager:
    def __init__(self):
        self._connections: list[AgentConnection] = []

    async def connect(self, ws: WebSocket, agent_id: str | None = None) -> AgentConnection:
        await ws.accept()
        conn = AgentConnection(ws, agent_id)
        self._connections.append(conn)
        logger.info("Agent connected: %s (total: %d)", conn.agent_id, len(self._connections))
        return conn

    def disconnect(self, conn: AgentConnection) -> None:
        if conn in self._connections:
            self._connections.remove(conn)
            logger.info("Agent disconnected: %s (total: %d)", conn.agent_id, len(self._connections))

    @property
    def active_count(self) -> int:
        return len(self._connections)

    async def broadcast(self, message: dict) -> None:
        stale: list[AgentConnection] = []
        for conn in self._connections:
            try:
                await conn.ws.send_json(message)
            except Exception:
                logger.warning("Failed to send to agent %s, marking stale", conn.agent_id)
                stale.append(conn)
        for conn in stale:
            self.disconnect(conn)


manager = ConnectionManager()

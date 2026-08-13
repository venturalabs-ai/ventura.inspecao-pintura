"""Safe configuration for external MCP servers.

Protocol transport is intentionally injected; this module does not pretend that
arbitrary HTTP endpoints are MCP servers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlparse


class MCPTransport(Protocol):
    async def list_tools(self, server: MCPServer) -> list[dict[str, Any]]: ...

    async def call_tool(
        self, server: MCPServer, tool_name: str, arguments: dict[str, Any]
    ) -> dict[str, Any]: ...


@dataclass(frozen=True)
class MCPServer:
    server_id: str
    endpoint: str
    allowed_tools: frozenset[str]
    credential_ref: str | None = None
    active: bool = True
    timeout_seconds: float = 20.0
    max_payload_bytes: int = 256_000

    def __post_init__(self) -> None:
        parsed = urlparse(self.endpoint)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError("MCP endpoint must be an HTTPS URL")
        if parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("loopback MCP endpoints are forbidden")
        if self.timeout_seconds <= 0 or self.max_payload_bytes <= 0:
            raise ValueError("MCP limits must be positive")

    def public_dict(self) -> dict[str, Any]:
        return {
            "server_id": self.server_id,
            "endpoint": self.endpoint,
            "allowed_tools": sorted(self.allowed_tools),
            "active": self.active,
            "timeout_seconds": self.timeout_seconds,
            "max_payload_bytes": self.max_payload_bytes,
        }


@dataclass
class MCPRegistry:
    _servers: dict[str, MCPServer] = field(default_factory=dict)

    def register(self, server: MCPServer) -> None:
        if server.server_id in self._servers:
            raise ValueError(f"MCP server already registered: {server.server_id}")
        self._servers[server.server_id] = server

    def get(self, server_id: str) -> MCPServer:
        server = self._servers.get(server_id)
        if server is None:
            raise KeyError(f"unknown MCP server: {server_id}")
        if not server.active:
            raise PermissionError(f"MCP server is inactive: {server_id}")
        return server

    async def call(
        self,
        transport: MCPTransport,
        server_id: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        server = self.get(server_id)
        if tool_name not in server.allowed_tools:
            raise PermissionError(f"tool is not allowed on server {server_id}: {tool_name}")
        return await transport.call_tool(server, tool_name, arguments)

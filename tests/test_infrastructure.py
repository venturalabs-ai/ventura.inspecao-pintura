import pytest

from ventura_inspecao_pintura.infrastructure.mcp import MCPRegistry, MCPServer
from ventura_inspecao_pintura.infrastructure.observability import Observability


def test_mcp_rejects_insecure_and_loopback_endpoints() -> None:
    with pytest.raises(ValueError):
        MCPServer("bad", "http://example.com", frozenset({"inspect"}))
    with pytest.raises(ValueError):
        MCPServer("local", "https://localhost", frozenset({"inspect"}))


def test_mcp_public_serialization_redacts_credential_reference() -> None:
    server = MCPServer(
        "standards",
        "https://mcp.example.com",
        frozenset({"get_acceptance_criteria"}),
        credential_ref="secret/production/mcp-token",
    )
    assert "credential_ref" not in server.public_dict()
    assert "secret" not in str(server.public_dict())


@pytest.mark.asyncio
async def test_mcp_blocks_tool_outside_allowlist() -> None:
    class Transport:
        async def list_tools(self, server: MCPServer) -> list[dict[str, object]]:
            return []

        async def call_tool(
            self, server: MCPServer, tool_name: str, arguments: dict[str, object]
        ) -> dict[str, object]:
            return {"ok": True}

    registry = MCPRegistry()
    registry.register(MCPServer("standards", "https://mcp.example.com", frozenset({"read"})))
    with pytest.raises(PermissionError):
        await registry.call(Transport(), "standards", "write", {})


def test_noop_observability_is_safe() -> None:
    with Observability().operation("inspection.evaluate", {"outcome": "hold"}) as span:
        span.set_attribute("inspection.type", "coating")

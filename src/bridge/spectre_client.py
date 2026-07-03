"""Stdio MCP client wrapper for Spectre."""

from __future__ import annotations

from contextlib import AsyncExitStack
import logging
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


LOGGER = logging.getLogger("bridge.spectre")


class SpectreClient:
    def __init__(self, command: str = "uvx", args: list[str] | None = None) -> None:
        self._command = command
        self._args = args or ["spectre-mcp"]
        self._stack: AsyncExitStack | None = None
        self._session: ClientSession | None = None

    async def connect(self) -> None:
        if self._session is not None:
            return

        stack = AsyncExitStack()
        params = StdioServerParameters(command=self._command, args=self._args)
        read_stream, write_stream = await stack.enter_async_context(stdio_client(params))
        session = await stack.enter_async_context(ClientSession(read_stream, write_stream))
        await session.initialize()
        self._stack = stack
        self._session = session
        LOGGER.info("connected to Spectre MCP")

    async def close(self) -> None:
        if self._stack is not None:
            await self._stack.aclose()
        self._stack = None
        self._session = None
        LOGGER.info("closed Spectre MCP client")

    async def startup_check(self, account: str) -> None:
        await self.call_tool("list_accounts", {})
        await self.call_tool("pool_status", {})
        await self.call_tool("set_active_account", {"account": account})
        await self.call_tool("set_auto_rotate", {"enabled": False})
        LOGGER.info("verified Spectre account and disabled auto-rotate")

    async def list_tool_names(self) -> list[str]:
        session = self._require_session()
        result = await session.list_tools()
        return [tool.name for tool in result.tools]

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        session = self._require_session()
        result = await session.call_tool(name, arguments or {})
        if hasattr(result, "model_dump"):
            return result.model_dump(mode="json", exclude_none=True)
        return result

    def _require_session(self) -> ClientSession:
        if self._session is None:
            raise RuntimeError("Spectre MCP client is not connected")
        return self._session

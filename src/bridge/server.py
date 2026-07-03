"""Streamable HTTP MCP wrapper around Spectre MCP."""

from __future__ import annotations

import contextlib
import logging
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route
import uvicorn

from bridge.config import BridgeConfig, load_config
from bridge.rate_limit import HourlyRateLimiter
from bridge.spectre_client import SpectreClient
from bridge.tool_filter import filter_exposed_tool_names, is_exposable_tool_name


LOGGER = logging.getLogger("bridge.server")


class DynamicMCPApp:
    def __init__(self, holder: dict[str, Any]) -> None:
        self._holder = holder

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        app = self._holder.get("asgi")
        if app is None:
            response = JSONResponse({"error": "MCP server is not ready"}, status_code=503)
            await response(scope, receive, send)
            return
        await app(scope, receive, send)


async def select_exposed_tools(spectre_client: Any) -> list[str]:
    names = await spectre_client.list_tool_names()
    return filter_exposed_tool_names(names)


class BearerAuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: Any, config: BridgeConfig) -> None:
        super().__init__(app)
        self._config = config

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        if not self._config.bearer_token:
            return await call_next(request)
        if not request.url.path.startswith(self._config.mcp_mount_path):
            return await call_next(request)
        expected = f"Bearer {self._config.bearer_token}"
        if request.headers.get("authorization") != expected:
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


def build_mcp_server(
    config: BridgeConfig,
    spectre_client: Any,
    exposed_tool_names: list[str],
) -> FastMCP:
    limiter = HourlyRateLimiter(config.max_tool_calls_per_hour)
    request_counts: dict[str, int] = {}
    mcp = FastMCP(
        "spectre-x-chatgpt-bridge",
        instructions="Read-only Spectre X/Twitter research bridge.",
        host=config.host,
        port=config.port,
        streamable_http_path="/",
        stateless_http=True,
        json_response=True,
        log_level=config.log_level,
        transport_security=TransportSecuritySettings(
            allowed_hosts=config.allowed_hosts,
            allowed_origins=config.allowed_origins,
        ),
    )

    for tool_name in exposed_tool_names:
        if not is_exposable_tool_name(tool_name):
            continue

        def make_proxy(captured_tool_name: str):
            async def proxy_tool(arguments: dict[str, Any] | None = None) -> Any:
                if not is_exposable_tool_name(captured_tool_name):
                    raise ToolError("Tool is not exposed by the read-only bridge")

                rate = limiter.try_acquire(captured_tool_name)
                if not rate.allowed:
                    LOGGER.warning(
                        "rate_limit tool=%s retry_after_seconds=%s",
                        captured_tool_name,
                        rate.retry_after_seconds,
                    )
                    raise ToolError(
                        f"Rate limit exceeded. Retry after {rate.retry_after_seconds} seconds."
                    )

                request_counts[captured_tool_name] = request_counts.get(captured_tool_name, 0) + 1
                count = request_counts[captured_tool_name]
                LOGGER.info("tool_call tool=%s count=%s", captured_tool_name, count)
                try:
                    result = await spectre_client.call_tool(captured_tool_name, arguments or {})
                except Exception as exc:
                    LOGGER.exception("tool_failure tool=%s count=%s", captured_tool_name, count)
                    raise ToolError(f"Spectre tool failed: {_safe_error(exc)}") from exc
                LOGGER.info("tool_success tool=%s count=%s", captured_tool_name, count)
                return result

            return proxy_tool

        proxy_tool = make_proxy(tool_name)
        proxy_tool.__name__ = tool_name
        proxy_tool.__doc__ = f"Read-only proxy for Spectre tool `{tool_name}`."
        mcp.tool(name=tool_name)(proxy_tool)

    return mcp


def build_app(config: BridgeConfig, spectre_client: Any | None = None) -> Starlette:
    client = spectre_client or SpectreClient()
    mcp_holder: dict[str, Any] = {}

    async def health(request: Request) -> JSONResponse:
        del request
        return JSONResponse(
            {
                "status": "ok",
                "host": config.host,
                "port": config.port,
                "mcp_path_configured": True,
            }
        )

    @contextlib.asynccontextmanager
    async def lifespan(app: Starlette):
        del app
        await client.connect()
        await client.startup_check(config.account)
        exposed = await select_exposed_tools(client)
        LOGGER.info("exposed_tools count=%s names=%s", len(exposed), ",".join(exposed))
        mcp_holder["server"] = build_mcp_server(config, client, exposed)
        mcp_holder["asgi"] = mcp_holder["server"].streamable_http_app()
        try:
            async with mcp_holder["server"].session_manager.run():
                yield
        finally:
            await client.close()

    app = Starlette(
        routes=[
            Route("/health", health, methods=["GET"]),
            Mount(config.mcp_mount_path, app=DynamicMCPApp(mcp_holder)),
        ],
        lifespan=lifespan,
    )
    app.add_middleware(BearerAuthMiddleware, config=config)
    return app


def run() -> None:
    config = load_config()
    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    app = build_app(config)
    uvicorn.run(app, host=config.host, port=config.port, log_level=config.log_level.lower())


def _safe_error(exc: Exception) -> str:
    text = str(exc)
    redacted_words = ("auth_token", "ct0", "openai", "bearer", "token", "cookie")
    lowered = text.lower()
    if any(word in lowered for word in redacted_words):
        return "redacted upstream error"
    return text[:300]


if __name__ == "__main__":
    run()

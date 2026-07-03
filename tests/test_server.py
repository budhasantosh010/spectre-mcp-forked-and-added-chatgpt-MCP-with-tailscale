import pytest
from starlette.testclient import TestClient

from bridge.config import BridgeConfig
from bridge.server import _safe_error, build_app, select_exposed_tools


class FakeSpectreClient:
    def __init__(self, tool_names):
        self.tool_names = tool_names
        self.calls = []
        self.connected = False
        self.closed = False

    async def connect(self):
        self.connected = True

    async def close(self):
        self.closed = True

    async def startup_check(self, account):
        self.calls.append(("startup_check", {"account": account}))

    async def list_tool_names(self):
        return list(self.tool_names)

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        return {"tool": name, "arguments": arguments}


@pytest.mark.asyncio
async def test_select_exposed_tools_filters_spectre_tool_names():
    client = FakeSpectreClient(
        [
            "pool_status",
            "search",
            "delete_tweet",
            "set_active_account",
            "get_user_media",
        ]
    )

    names = await select_exposed_tools(client)

    assert names == ["pool_status", "search", "get_user_media"]


def test_health_endpoint_does_not_require_bearer_token():
    config = BridgeConfig(
        mcp_route_secret="x" * 32,
        mcp_bearer_token="y" * 32,
    )
    app = build_app(config, FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = test_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["host"] == "127.0.0.1"


def test_mcp_route_requires_configured_bearer_token():
    config = BridgeConfig(
        mcp_route_secret="x" * 32,
        mcp_bearer_token="y" * 32,
    )
    app = build_app(config, FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = test_client.post("/mcp/" + ("x" * 32), json={})

    assert response.status_code == 401


def post_initialize(test_client, secret, origin=None, host="127.0.0.1:3000"):
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        "Host": host,
        "MCP-Protocol-Version": "2025-06-18",
    }
    if origin is not None:
        headers["Origin"] = origin
    return test_client.post(
        f"/mcp/{secret}/",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "pytest", "version": "0.1.0"},
            },
        },
    )


def test_mcp_initialize_allows_chatgpt_origin():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret, "https://chatgpt.com")

    assert response.status_code == 200


def test_mcp_initialize_allows_chat_openai_origin():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret, "https://chat.openai.com")

    assert response.status_code == 200


def test_mcp_initialize_allows_local_dev_origin():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret, "http://127.0.0.1:3000")

    assert response.status_code == 200


def test_mcp_initialize_allows_missing_origin():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret)

    assert response.status_code == 200


def test_mcp_initialize_allows_local_127_host():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret, host="127.0.0.1:3000")

    assert response.status_code == 200


def test_mcp_initialize_allows_localhost_host():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret, host="localhost:3000")

    assert response.status_code == 200


def test_mcp_initialize_allows_configured_funnel_host():
    secret = "x" * 32
    config = BridgeConfig(
        mcp_route_secret=secret,
        allowed_hosts="desktop-fdce9ak.taila47816.ts.net",
    )
    app = build_app(config, FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(
            test_client,
            secret,
            host="desktop-fdce9ak.taila47816.ts.net",
        )

    assert response.status_code == 200


def test_mcp_initialize_rejects_unknown_host():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret, host="evil.example")

    assert response.status_code == 421


def test_mcp_initialize_rejects_unknown_origin():
    secret = "x" * 32
    app = build_app(BridgeConfig(mcp_route_secret=secret), FakeSpectreClient(["pool_status"]))

    with TestClient(app) as test_client:
        response = post_initialize(test_client, secret, "https://evil.example")

    assert response.status_code == 403


def test_safe_error_redacts_token_shaped_messages():
    message = _safe_error(Exception("auth_token=abc; ct0=def"))

    assert message == "redacted upstream error"

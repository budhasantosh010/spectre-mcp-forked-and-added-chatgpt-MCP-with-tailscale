import pytest
from pydantic import ValidationError

from bridge.config import BridgeConfig


def test_config_defaults_bind_to_localhost_only():
    config = BridgeConfig(mcp_route_secret="x" * 32)

    assert config.host == "127.0.0.1"
    assert config.port == 3000
    assert config.account == "secondary"
    assert config.max_tool_calls_per_hour == 120
    assert config.allowed_origins == [
        "https://chatgpt.com",
        "https://chat.openai.com",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
    ]
    assert config.allowed_hosts == [
        "127.0.0.1",
        "127.0.0.1:*",
        "localhost",
        "localhost:*",
    ]


def test_config_rejects_non_localhost_bind_address():
    with pytest.raises(ValidationError):
        BridgeConfig(mcp_host="0.0.0.0", mcp_route_secret="x" * 32)


def test_config_rejects_short_route_secret():
    with pytest.raises(ValidationError):
        BridgeConfig(mcp_route_secret="short")


def test_config_accepts_optional_bearer_token_but_requires_length():
    assert BridgeConfig(
        mcp_route_secret="x" * 32,
        mcp_bearer_token="y" * 32,
    ).bearer_token == "y" * 32

    with pytest.raises(ValidationError):
        BridgeConfig(mcp_route_secret="x" * 32, mcp_bearer_token="tiny")


def test_config_merges_custom_origins_with_local_dev_origins():
    config = BridgeConfig(
        mcp_route_secret="x" * 32,
        allowed_origins="https://chatgpt.com, https://example.test",
    )

    assert config.allowed_origins == [
        "https://chatgpt.com",
        "https://example.test",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
    ]


def test_config_merges_custom_hosts_with_local_hosts():
    config = BridgeConfig(
        mcp_route_secret="x" * 32,
        allowed_hosts="127.0.0.1, localhost, desktop-fdce9ak.taila47816.ts.net",
    )

    assert config.allowed_hosts == [
        "127.0.0.1",
        "127.0.0.1:*",
        "localhost",
        "localhost:*",
        "desktop-fdce9ak.taila47816.ts.net",
    ]

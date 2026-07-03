"""Configuration loading and validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from pydantic import AliasChoices, Field, ValidationError, field_validator
from pydantic import BaseModel, ConfigDict


ENV_FILE = Path(".env")
DEFAULT_ALLOWED_ORIGINS = (
    "https://chatgpt.com",
    "https://chat.openai.com",
)
LOCAL_DEV_ORIGINS = (
    "http://127.0.0.1:3000",
    "http://localhost:3000",
)
LOCAL_ALLOWED_HOSTS = (
    "127.0.0.1",
    "localhost",
)


class BridgeConfig(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    host: str = Field(
        "127.0.0.1",
        validation_alias=AliasChoices("MCP_HOST", "mcp_host"),
    )
    port: int = Field(
        3000,
        ge=1,
        le=65535,
        validation_alias=AliasChoices("MCP_PORT", "mcp_port"),
    )
    mcp_route_secret: str = Field(
        ...,
        min_length=32,
        validation_alias=AliasChoices("MCP_ROUTE_SECRET", "mcp_route_secret"),
    )
    bearer_token: str | None = Field(
        None,
        validation_alias=AliasChoices("MCP_BEARER_TOKEN", "mcp_bearer_token"),
    )
    account: str = Field(
        "secondary",
        min_length=1,
        validation_alias=AliasChoices("SPECTRE_ACCOUNT", "spectre_account"),
    )
    max_tool_calls_per_hour: int = Field(
        120,
        ge=1,
        validation_alias=AliasChoices(
            "MAX_TOOL_CALLS_PER_HOUR",
            "max_tool_calls_per_hour",
        ),
    )
    log_level: str = Field(
        "INFO",
        validation_alias=AliasChoices("LOG_LEVEL", "log_level"),
    )
    allowed_origins: list[str] = Field(
        default_factory=lambda: list(DEFAULT_ALLOWED_ORIGINS),
        validation_alias=AliasChoices("ALLOWED_ORIGINS", "allowed_origins"),
        validate_default=True,
    )
    allowed_hosts: list[str] = Field(
        default_factory=lambda: list(LOCAL_ALLOWED_HOSTS),
        validation_alias=AliasChoices("ALLOWED_HOSTS", "allowed_hosts"),
        validate_default=True,
    )

    @field_validator("host")
    @classmethod
    def host_must_be_loopback(cls, value: str) -> str:
        if value != "127.0.0.1":
            raise ValueError("MCP_HOST must be 127.0.0.1")
        return value

    @field_validator("bearer_token")
    @classmethod
    def bearer_token_must_be_long(cls, value: str | None) -> str | None:
        if value in (None, ""):
            return None
        if len(value) < 32:
            raise ValueError("MCP_BEARER_TOKEN must be at least 32 characters")
        return value

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL")
        return normalized

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: list[str] | str) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return [item.strip() for item in value if item.strip()]

    @field_validator("allowed_origins")
    @classmethod
    def include_local_dev_origins(cls, origins: list[str]) -> list[str]:
        merged: list[str] = []
        for origin in [*origins, *LOCAL_DEV_ORIGINS]:
            if origin not in merged:
                merged.append(origin)
        return merged

    @field_validator("allowed_hosts", mode="before")
    @classmethod
    def parse_allowed_hosts(cls, value: list[str] | str) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return [item.strip() for item in value if item.strip()]

    @field_validator("allowed_hosts")
    @classmethod
    def include_local_hosts(cls, hosts: list[str]) -> list[str]:
        merged: list[str] = []
        for host in [*LOCAL_ALLOWED_HOSTS, *hosts]:
            if host not in merged:
                merged.append(host)
            if host in LOCAL_ALLOWED_HOSTS:
                wildcard = f"{host}:*"
                if wildcard not in merged:
                    merged.append(wildcard)
        return merged

    @property
    def mcp_mount_path(self) -> str:
        return f"/mcp/{self.mcp_route_secret}"


def load_config(env_file: Path = ENV_FILE, overrides: dict[str, Any] | None = None) -> BridgeConfig:
    values: dict[str, Any] = {}
    if env_file.exists():
        values.update({key: value for key, value in dotenv_values(env_file).items() if value is not None})
    if overrides:
        values.update(overrides)
    try:
        return BridgeConfig(**values)
    except ValidationError:
        raise

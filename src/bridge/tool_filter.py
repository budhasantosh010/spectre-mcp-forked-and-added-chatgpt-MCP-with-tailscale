"""Read-only Spectre tool filtering.

The filter is intentionally conservative. Exact read-only tools from the spec are
allowed, safe get/search/list prefixes are allowed, and destructive terms are
blocked unless the name is a documented exact read-only exception.
"""

from __future__ import annotations

from collections.abc import Iterable


INTERNAL_STARTUP_TOOLS = frozenset(
    {
        "set_active_account",
        "set_auto_rotate",
    }
)

EXPOSED_EXPLICIT_ALLOWLIST = frozenset(
    {
        "list_accounts",
        "pool_status",
        "search",
        "search_users",
        "get_user",
        "get_user_tweets",
        "get_user_tweets_and_replies",
        "get_user_media",
        "get_tweet",
        "get_tweet_replies",
        "get_thread",
        "get_retweeters",
        "get_favoriters",
        "get_similar_posts",
        "get_trends",
        "get_bookmarks",
        "search_bookmarks",
        "get_bookmark_folders",
        "get_bookmark_folder_timeline",
        "get_dm_inbox",
        "get_dm_conversation",
        "search_dm",
        "get_home_timeline",
        "get_notifications",
    }
)

SAFE_PREFIXES = ("get_", "search_", "list_")

BLOCKED_TERMS = (
    "post",
    "tweet_create",
    "delete",
    "like",
    "unlike",
    "retweet",
    "unretweet",
    "bookmark_tweet",
    "unbookmark",
    "follow",
    "unfollow",
    "send_dm",
    "dm_send",
    "block",
    "unblock",
    "mute",
    "unmute",
    "create",
    "edit",
    "update",
    "schedule",
    "draft",
    "pin",
    "unpin",
    "upload",
    "media",
    "list_create",
    "list_update",
    "list_delete",
    "community_join",
    "community_leave",
    "vote",
    "rate",
    "highlight_create",
    "highlight_delete",
)

READ_ONLY_BLOCK_TERM_EXCEPTIONS = frozenset({"get_user_media"})


def normalize_tool_name(name: str) -> str:
    return name.strip().lower()


def is_blocked_tool_name(name: str) -> bool:
    normalized = normalize_tool_name(name)
    if normalized in READ_ONLY_BLOCK_TERM_EXCEPTIONS:
        return False
    return any(normalized.startswith(term) or term in normalized for term in BLOCKED_TERMS)


def is_exposable_tool_name(name: str) -> bool:
    normalized = normalize_tool_name(name)
    if normalized in INTERNAL_STARTUP_TOOLS:
        return False
    if normalized in EXPOSED_EXPLICIT_ALLOWLIST:
        return True
    if is_blocked_tool_name(normalized):
        return False
    return normalized.startswith(SAFE_PREFIXES)


def filter_exposed_tool_names(names: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    exposed: list[str] = []
    for name in names:
        normalized = normalize_tool_name(name)
        if normalized in seen:
            continue
        seen.add(normalized)
        if is_exposable_tool_name(normalized):
            exposed.append(normalized)
    return exposed

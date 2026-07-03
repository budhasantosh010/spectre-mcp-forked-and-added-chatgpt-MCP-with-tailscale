from bridge.tool_filter import (
    EXPOSED_EXPLICIT_ALLOWLIST,
    filter_exposed_tool_names,
    is_blocked_tool_name,
    is_exposable_tool_name,
)


def test_explicit_read_only_tools_are_exposable():
    for name in EXPOSED_EXPLICIT_ALLOWLIST:
        assert is_exposable_tool_name(name), name


def test_internal_account_switch_tools_are_not_exposed():
    assert not is_exposable_tool_name("set_active_account")
    assert not is_exposable_tool_name("set_auto_rotate")


def test_safe_prefix_tools_are_exposable_when_not_blocked():
    assert is_exposable_tool_name("get_profile_highlights")
    assert is_exposable_tool_name("search_spaces")
    assert is_exposable_tool_name("list_public_topics")


def test_blocked_words_override_safe_prefixes_for_unknown_tools():
    assert is_blocked_tool_name("get_delete_history")
    assert is_blocked_tool_name("search_bookmark_tweet_events")
    assert is_blocked_tool_name("list_create_candidates")
    assert not is_exposable_tool_name("get_delete_history")
    assert not is_exposable_tool_name("search_bookmark_tweet_events")
    assert not is_exposable_tool_name("list_create_candidates")


def test_get_user_media_is_the_only_media_exception():
    assert is_exposable_tool_name("get_user_media")
    assert is_blocked_tool_name("upload_media")
    assert is_blocked_tool_name("get_media_upload_status")
    assert not is_exposable_tool_name("upload_media")
    assert not is_exposable_tool_name("get_media_upload_status")


def test_filter_exposed_tool_names_keeps_order_and_removes_blocked_tools():
    names = [
        "post_tweet",
        "pool_status",
        "get_user",
        "delete_tweet",
        "search_users",
        "set_active_account",
        "get_user_media",
    ]

    assert filter_exposed_tool_names(names) == [
        "pool_status",
        "get_user",
        "search_users",
        "get_user_media",
    ]

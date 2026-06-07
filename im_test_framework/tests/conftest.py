import json
import os
import uuid
from pathlib import Path
from urllib.parse import urlparse

import pytest

from im_test_framework.clients.channel_ws_client import ChannelClientOptions, ChannelWsClient
from im_test_framework.clients.group_ws_client import GroupClientOptions, GroupWsClient
from im_test_framework.clients.private_ws_client import PrivateClientOptions, PrivateWsClient
from im_test_framework.config import GroupTestConfig, WsAccount

FRAMEWORK_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROFILE_FILE = str(FRAMEWORK_ROOT / "data" / "runtime_profile.json")


def pytest_addoption(parser):
    group = parser.getgroup("im-ws")
    group.addoption("--profile-file", action="store", default=DEFAULT_PROFILE_FILE)
    group.addoption("--ws-url", action="store", default="ws://im-websocket.ramon2025.com:1805")
    group.addoption("--group-id", action="store", default="")
    group.addoption("--channel-id", action="store", default="")

    group.addoption("--sender-user-id", action="store", default="")
    group.addoption("--sender-token", action="store", default="")

    group.addoption("--receiver-user-id", action="store", default="")
    group.addoption("--receiver-token", action="store", default="")

    group.addoption("--batch-count", action="store", type=int, default=50)
    group.addoption("--batch-interval-ms", action="store", type=int, default=200)
    group.addoption("--ack-wait-seconds", action="store", type=int, default=30)
    group.addoption("--deliver-wait-seconds", action="store", type=int, default=60)

    group.addoption("--content-prefix", action="store", default="群丢失自动化")
    group.addoption("--content-format", action="store", default="bmessage")
    group.addoption("--msg-type", action="store", type=int, default=5)
    group.addoption("--encrypt", action="store", type=int, default=0)


def _load_profile(pytestconfig) -> dict:
    profile_file = pytestconfig.getoption("profile_file")
    if not profile_file:
        return {}
    p = Path(profile_file)
    if not p.is_absolute():
        p = FRAMEWORK_ROOT / p
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _opt_or_profile(pytestconfig, profile: dict, opt_name: str, profile_key: str, default):
    val = pytestconfig.getoption(opt_name)
    if val not in ("", 0, None):
        return val
    return profile.get(profile_key, default)


def _required_or_skip(value: str, name: str) -> str:
    if value:
        lowered = str(value).lower()
        if "replace_with_" in lowered or "your_" in lowered or "你的" in lowered:
            pytest.skip(f"invalid placeholder value for {name}: {value}")
        return value
    pytest.skip(f"missing required option: {name}")


@pytest.fixture(scope="session")
def group_test_config(pytestconfig) -> GroupTestConfig:
    profile = _load_profile(pytestconfig)

    sender_user_id = _required_or_skip(
        str(_opt_or_profile(pytestconfig, profile, "sender_user_id", "sender_user_id", "")),
        "--sender-user-id or profile.sender_user_id",
    )
    sender_token = _required_or_skip(
        str(_opt_or_profile(pytestconfig, profile, "sender_token", "sender_token", "")),
        "--sender-token or profile.sender_token",
    )
    group_id_raw = _opt_or_profile(pytestconfig, profile, "group_id", "group_id", "")
    if group_id_raw in ("", None):
        group_id_raw = _opt_or_profile(pytestconfig, profile, "channel_id", "channel_id", "")
    group_id = _required_or_skip(
        str(group_id_raw),
        "--group-id or profile.group_id (or channel_id as fallback)",
    )

    ws_url = str(_opt_or_profile(pytestconfig, profile, "ws_url", "ws_url", "ws://im-websocket.ramon2025.com:1805"))

    sender = WsAccount(
        user_id=int(sender_user_id),
        token=sender_token,
        device_token=f"pytest_sender_{uuid.uuid4().hex[:8]}",
    )

    receiver_user_id = str(_opt_or_profile(pytestconfig, profile, "receiver_user_id", "receiver_user_id", ""))
    receiver_token = str(_opt_or_profile(pytestconfig, profile, "receiver_token", "receiver_token", ""))
    receiver = None
    if receiver_user_id and receiver_token:
        receiver = WsAccount(
            user_id=int(receiver_user_id),
            token=receiver_token,
            device_token=f"pytest_receiver_{uuid.uuid4().hex[:8]}",
        )

    return GroupTestConfig(
        ws_url=ws_url,
        group_id=int(group_id),
        sender=sender,
        receiver=receiver,
        batch_count=int(_opt_or_profile(pytestconfig, profile, "batch_count", "batch_count", 50)),
        batch_interval_ms=int(_opt_or_profile(pytestconfig, profile, "batch_interval_ms", "batch_interval_ms", 200)),
        ack_wait_seconds=int(_opt_or_profile(pytestconfig, profile, "ack_wait_seconds", "ack_wait_seconds", 30)),
        deliver_wait_seconds=int(_opt_or_profile(pytestconfig, profile, "deliver_wait_seconds", "deliver_wait_seconds", 60)),
        content_prefix=str(_opt_or_profile(pytestconfig, profile, "content_prefix", "content_prefix", "群丢失自动化")),
        content_format=str(_opt_or_profile(pytestconfig, profile, "content_format", "content_format", "bmessage")),
        msg_type=int(_opt_or_profile(pytestconfig, profile, "msg_type", "msg_type", 5)),
        encrypt=int(_opt_or_profile(pytestconfig, profile, "encrypt", "encrypt", 0)),
    )


@pytest.fixture(scope="session")
def channel_id(pytestconfig) -> int:
    profile = _load_profile(pytestconfig)
    channel_id_val = _opt_or_profile(pytestconfig, profile, "channel_id", "channel_id", "")
    if channel_id_val in ("", None):
        pytest.fail("channel_id missing: pass --channel-id or set profile.channel_id")
    channel_id_str = str(channel_id_val).strip()
    if not channel_id_str.isdigit() or int(channel_id_str) <= 0:
        pytest.fail(f"channel_id invalid: {channel_id_val}")
    return int(channel_id_str)


@pytest.fixture
def sender_client(group_test_config: GroupTestConfig):
    client = GroupWsClient(
        name="sender",
        options=GroupClientOptions(
            ws_url=group_test_config.ws_url,
            account=group_test_config.sender,
            group_id=group_test_config.group_id,
        ),
    )
    client.connect()
    if not client.wait_until_logged_in(timeout_seconds=10):
        client.close()
        pytest.fail("sender login timeout")
    yield client
    client.close()


@pytest.fixture
def receiver_client(group_test_config: GroupTestConfig):
    if not group_test_config.receiver:
        pytest.skip("receiver not configured; pass --receiver-user-id/--receiver-token or set profile")

    client = GroupWsClient(
        name="receiver",
        options=GroupClientOptions(
            ws_url=group_test_config.ws_url,
            account=group_test_config.receiver,
            group_id=group_test_config.group_id,
        ),
    )
    client.connect()
    if not client.wait_until_logged_in(timeout_seconds=10):
        client.close()
        pytest.fail("receiver login timeout")
    yield client
    client.close()


@pytest.fixture
def channel_sender_client(group_test_config: GroupTestConfig, channel_id: int):
    client = ChannelWsClient(
        name="channel_sender",
        options=ChannelClientOptions(
            ws_url=group_test_config.ws_url,
            account=group_test_config.sender,
            channel_id=channel_id,
        ),
    )
    client.connect()
    if not client.wait_until_logged_in(timeout_seconds=10):
        client.close()
        pytest.fail("channel sender login timeout")
    yield client
    client.close()


@pytest.fixture
def channel_receiver_client(group_test_config: GroupTestConfig, channel_id: int):
    if not group_test_config.receiver:
        pytest.skip("receiver not configured; pass --receiver-user-id/--receiver-token or set profile")

    client = ChannelWsClient(
        name="channel_receiver",
        options=ChannelClientOptions(
            ws_url=group_test_config.ws_url,
            account=group_test_config.receiver,
            channel_id=channel_id,
        ),
    )
    client.connect()
    if not client.wait_until_logged_in(timeout_seconds=10):
        client.close()
        pytest.fail("channel receiver login timeout")
    yield client
    client.close()


@pytest.fixture
def private_sender_client(group_test_config: GroupTestConfig):
    if not group_test_config.receiver:
        pytest.skip("receiver not configured; pass --receiver-user-id/--receiver-token or set profile")

    client = PrivateWsClient(
        name="private_sender",
        options=PrivateClientOptions(
            ws_url=group_test_config.ws_url,
            account=group_test_config.sender,
            peer_user_id=group_test_config.receiver.user_id,
        ),
    )
    client.connect()
    if not client.wait_until_logged_in(timeout_seconds=10):
        client.close()
        pytest.fail("private sender login timeout")
    yield client
    client.close()


@pytest.fixture
def private_receiver_client(group_test_config: GroupTestConfig):
    if not group_test_config.receiver:
        pytest.skip("receiver not configured; pass --receiver-user-id/--receiver-token or set profile")

    client = PrivateWsClient(
        name="private_receiver",
        options=PrivateClientOptions(
            ws_url=group_test_config.ws_url,
            account=group_test_config.receiver,
            peer_user_id=group_test_config.sender.user_id,
        ),
    )
    client.connect()
    if not client.wait_until_logged_in(timeout_seconds=10):
        client.close()
        pytest.fail("private receiver login timeout")
    yield client
    client.close()


@pytest.fixture(autouse=True)
def allure_run_context(group_test_config: GroupTestConfig, pytestconfig):
    """Inject key runtime context into Allure report for leadership-readable summaries."""
    try:
        import allure

        ws_url = group_test_config.ws_url
        host = urlparse(ws_url).netloc or ws_url
        run_id = os.getenv("IM_RUN_ID", "")
        case_id = os.getenv("IM_CASE_ID", "")

        allure.dynamic.parameter("environment_host", host)
        allure.dynamic.parameter("ws_url", ws_url)
        allure.dynamic.parameter("group_id", str(group_test_config.group_id))
        ch_id = pytestconfig.getoption("channel_id")
        if ch_id:
            allure.dynamic.parameter("channel_id", str(ch_id))
        allure.dynamic.parameter("sender_user_id", str(group_test_config.sender.user_id))
        allure.dynamic.parameter(
            "receiver_user_id",
            str(group_test_config.receiver.user_id) if group_test_config.receiver else "N/A",
        )
        allure.dynamic.parameter("batch_count", str(group_test_config.batch_count))
        allure.dynamic.parameter("batch_interval_ms", str(group_test_config.batch_interval_ms))
        allure.dynamic.parameter("ack_wait_seconds", str(group_test_config.ack_wait_seconds))
        allure.dynamic.parameter("deliver_wait_seconds", str(group_test_config.deliver_wait_seconds))
        allure.dynamic.parameter("content_format", str(group_test_config.content_format))
        allure.dynamic.parameter("msg_type", str(group_test_config.msg_type))
        allure.dynamic.parameter("encrypt", str(group_test_config.encrypt))
        if run_id:
            allure.dynamic.parameter("run_id", run_id)
        if case_id:
            allure.dynamic.parameter("case_id", case_id)
    except Exception:
        pass

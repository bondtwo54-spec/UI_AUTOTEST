import os
from dataclasses import dataclass


@dataclass
class WsAccount:
    user_id: int
    token: str
    device_token: str


@dataclass
class GroupTestConfig:
    ws_url: str
    group_id: int
    sender: WsAccount
    receiver: WsAccount | None
    batch_count: int
    batch_interval_ms: int
    ack_wait_seconds: int
    deliver_wait_seconds: int
    content_prefix: str
    content_format: str
    msg_type: int
    encrypt: int



def _required(name: str, value: str | None) -> str:
    if not value:
        raise ValueError(f"missing required config: {name}")
    return value



def load_config_from_env() -> GroupTestConfig:
    ws_url = os.getenv("IM_WS_URL", "ws://im-websocket.ramon2025.com:1805")
    group_id = int(_required("IM_GROUP_ID", os.getenv("IM_GROUP_ID")))

    sender = WsAccount(
        user_id=int(_required("IM_SENDER_USER_ID", os.getenv("IM_SENDER_USER_ID"))),
        token=_required("IM_SENDER_TOKEN", os.getenv("IM_SENDER_TOKEN")),
        device_token=os.getenv("IM_SENDER_DEVICE_TOKEN", "pytest_sender_device"),
    )

    receiver_user_id = os.getenv("IM_RECEIVER_USER_ID")
    receiver_token = os.getenv("IM_RECEIVER_TOKEN")
    receiver = None
    if receiver_user_id and receiver_token:
        receiver = WsAccount(
            user_id=int(receiver_user_id),
            token=receiver_token,
            device_token=os.getenv("IM_RECEIVER_DEVICE_TOKEN", "pytest_receiver_device"),
        )

    return GroupTestConfig(
        ws_url=ws_url,
        group_id=group_id,
        sender=sender,
        receiver=receiver,
        batch_count=int(os.getenv("IM_BATCH_COUNT", "50")),
        batch_interval_ms=int(os.getenv("IM_BATCH_INTERVAL_MS", "200")),
        ack_wait_seconds=int(os.getenv("IM_ACK_WAIT_SECONDS", "30")),
        deliver_wait_seconds=int(os.getenv("IM_DELIVER_WAIT_SECONDS", "60")),
        content_prefix=os.getenv("IM_CONTENT_PREFIX", "群丢失自动化"),
        content_format=os.getenv("IM_CONTENT_FORMAT", "bmessage"),
        msg_type=int(os.getenv("IM_MSG_TYPE", "5")),
        encrypt=int(os.getenv("IM_ENCRYPT", "0")),
    )

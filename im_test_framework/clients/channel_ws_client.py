import json
import threading
import time
import uuid
from dataclasses import dataclass

import websocket

from im_test_framework.config import WsAccount
from im_test_framework.pb import login_pb2, pub_pb2
from im_test_framework.pb.app_msg_pb2 import BMessage
from im_test_framework.pb.channel_pb2 import RadioChat, RadioChatAck
from im_test_framework.protocol.constants import (
    CMD_LOGIN,
    CMD_LOGIN_ACK,
    CMD_RADIO_CHAT,
    CMD_RADIO_CHAT_ACK,
    CMD_RADIO_CHAT_DELIVER,
    CMD_SYSTEM_PING,
)
from im_test_framework.protocol.packet import PacketCodec, PacketHeader


@dataclass
class ChannelClientOptions:
    ws_url: str
    account: WsAccount
    channel_id: int
    app_id: int = 1
    version: str = "2.10.2"
    client_type: int = 0
    channel_type: int = 1
    device_info: str = "pytest-ws-channel-client"


class ChannelWsClient:
    def __init__(self, name: str, options: ChannelClientOptions):
        self.name = name
        self.options = options

        self.ws: websocket.WebSocketApp | None = None
        self._thread: threading.Thread | None = None
        self._heartbeat_thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._msg_seq = 1

        self.is_running = False
        self.connected = False
        self.logged_in = False
        self.last_login_err: int | None = None

        self.sent_msg_ids: list[str] = []
        self.ack_msg_ids: set[str] = set()
        self.deliver_msg_ids: set[str] = set()
        self.ack_errcodes: dict[str, int] = {}

    def _next_seq(self) -> int:
        with self._lock:
            seq = self._msg_seq
            self._msg_seq += 1
            return seq

    def _send_packet(self, command: int, body: bytes) -> None:
        if not self.ws:
            raise RuntimeError("ws not initialized")
        packet = PacketCodec.encode(
            PacketHeader(command=command, app_id=self.options.app_id, msg_seq=self._next_seq()),
            body,
        )
        self.ws.send(packet, websocket.ABNF.OPCODE_BINARY)

    def _gen_msg_id(self) -> str:
        return f"{self.options.account.user_id}_{int(time.time() * 1000)}_{self._next_seq()}_{uuid.uuid4().hex[:6]}"

    def _build_msg_body(self, content: str, content_format: str) -> bytes:
        if content_format == "bmessage":
            msg = BMessage()
            msg.contentType = 1
            msg.content = content
            return msg.SerializeToString()
        if content_format == "json":
            return json.dumps({"content": content}, ensure_ascii=False).encode("utf-8")
        return content.encode("utf-8")

    def send_login(self) -> None:
        payload = login_pb2.CMLogin()
        payload.sUserId = self.options.account.user_id
        payload.sLoginToken = self.options.account.token
        payload.sDeviceToken = self.options.account.device_token
        payload.nPushType = 0
        payload.sPushToken = ""
        payload.sVersionCode = self.options.version
        payload.sApnsToken = ""
        payload.clientType = self.options.client_type
        payload.channelType = self.options.channel_type
        payload.deviceInfo = self.options.device_info
        payload.deviceName = self.name
        self._send_packet(CMD_LOGIN, payload.SerializeToString())

    def send_heartbeat(self) -> None:
        ping = pub_pb2.SystemPing()
        ping.msgId = self._gen_msg_id()
        self._send_packet(CMD_SYSTEM_PING, ping.SerializeToString())

    def send_channel_message(
        self,
        content: str,
        encrypt: int = 0,
        content_format: str = "bmessage",
    ) -> str:
        if not self.logged_in:
            raise RuntimeError("not logged in")

        payload = RadioChat()
        payload.sFromId = self.options.account.user_id
        payload.sRadioId = self.options.channel_id
        payload.sMsgId = self._gen_msg_id()
        payload.msgTime = int(time.time() * 1000)
        payload.encrypt = int(encrypt)
        payload.sContent = self._build_msg_body(content, content_format)
        payload.extend = ""
        payload.sToId = 0
        payload.nNotifyCount = 0
        payload.parentMsgId = ""
        payload.botId = ""
        payload.IsEdit = 0
        payload.oldMsgId = ""

        self._send_packet(CMD_RADIO_CHAT, payload.SerializeToString())
        with self._lock:
            self.sent_msg_ids.append(payload.sMsgId)
        return payload.sMsgId

    def send_batch(
        self,
        batch_count: int,
        content_prefix: str,
        batch_interval_ms: int,
        encrypt: int,
        content_format: str,
    ) -> list[str]:
        sent_ids: list[str] = []
        run_nonce = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"
        for i in range(batch_count):
            msg_ts = int(time.time() * 1000)
            content = f"{content_prefix} | run={run_nonce} | idx={i + 1} | ts={msg_ts}"
            sent_ids.append(
                self.send_channel_message(
                    content=content,
                    encrypt=encrypt,
                    content_format=content_format,
                )
            )
            if i < batch_count - 1 and batch_interval_ms > 0:
                time.sleep(batch_interval_ms / 1000.0)
        return sent_ids

    def wait_until_logged_in(self, timeout_seconds: int = 10) -> bool:
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            if self.logged_in:
                return True
            time.sleep(0.1)
        return False

    def wait_for_ack(self, expected_msg_ids: list[str], timeout_seconds: int) -> bool:
        expected = set(expected_msg_ids)
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            with self._lock:
                if expected.issubset(self.ack_msg_ids):
                    return True
            time.sleep(0.2)
        return False

    def wait_for_deliver(self, expected_msg_ids: list[str], timeout_seconds: int) -> bool:
        expected = set(expected_msg_ids)
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            with self._lock:
                if expected.issubset(self.deliver_msg_ids):
                    return True
            time.sleep(0.2)
        return False

    def reset_metrics(self) -> None:
        with self._lock:
            self.sent_msg_ids = []
            self.ack_msg_ids.clear()
            self.deliver_msg_ids.clear()
            self.ack_errcodes.clear()

    def connect(self) -> None:
        if self.is_running:
            return
        self.ws = websocket.WebSocketApp(
            self.options.ws_url,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
        )
        self._thread = threading.Thread(target=self.ws.run_forever, daemon=True)
        self._thread.start()

        deadline = time.time() + 10
        while time.time() < deadline:
            if self.connected:
                return
            time.sleep(0.1)
        raise TimeoutError(f"{self.name} websocket connect timeout")

    def close(self) -> None:
        self.is_running = False
        self.logged_in = False
        self.connected = False
        if self.ws:
            self.ws.close()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

    def _on_open(self, ws):
        self.is_running = True
        self.connected = True
        self.send_login()

        def heartbeat_loop() -> None:
            while self.is_running:
                time.sleep(20)
                if self.ws and self.ws.sock and self.ws.sock.connected:
                    try:
                        self.send_heartbeat()
                    except Exception:
                        pass

        self._heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        self._heartbeat_thread.start()

    def _on_message(self, ws, message: bytes):
        try:
            header, body = PacketCodec.decode(message)
            if header.command == CMD_LOGIN_ACK:
                login_ack = login_pb2.CMLoginAck()
                login_ack.ParseFromString(body)
                self.last_login_err = int(login_ack.nErr)
                self.logged_in = login_ack.nErr == 0x8000
            elif header.command == CMD_RADIO_CHAT_ACK:
                ack = RadioChatAck()
                ack.ParseFromString(body)
                with self._lock:
                    self.ack_errcodes[ack.sMsgId] = int(ack.errcode)
                if ack.errcode == 0x8000:
                    with self._lock:
                        self.ack_msg_ids.add(ack.sMsgId)
            elif header.command == CMD_RADIO_CHAT_DELIVER:
                msg = RadioChat()
                msg.ParseFromString(body)
                with self._lock:
                    self.deliver_msg_ids.add(msg.sMsgId)
        except Exception:
            return

    def _on_error(self, ws, error):
        self.is_running = False

    def _on_close(self, ws, close_status_code, close_msg):
        self.is_running = False
        self.connected = False

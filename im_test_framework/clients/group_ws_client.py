import json
import threading
import time
import uuid
from dataclasses import dataclass

import websocket

from im_test_framework.pb import group_pb2, login_pb2, msg_pb2, pub_pb2
from im_test_framework.pb.app_msg_pb2 import BMessage
from im_test_framework.config import WsAccount
from im_test_framework.protocol.constants import (
    CMD_GROUP_CHAT,
    CMD_GROUP_CHAT_ACK,
    CMD_GROUP_CHAT_DELIVER,
    CMD_LOGIN,
    CMD_LOGIN_ACK,
    CMD_OFFLINE_MSG,
    CMD_OFFLINE_MSG_ACK,
    CMD_SYSTEM_PING,
    CMD_SYSTEM_PONG,
)
from im_test_framework.protocol.packet import PacketCodec, PacketHeader


@dataclass
class GroupClientOptions:
    ws_url: str
    account: WsAccount
    group_id: int
    app_id: int = 1
    version: str = "2.10.2"
    client_type: int = 0
    channel_type: int = 1
    device_info: str = "pytest-ws-client"


class GroupWsClient:
    def __init__(self, name: str, options: GroupClientOptions):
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
        self.login_ack_received = False
        self.last_ws_error: str | None = None
        self.last_close: tuple[int | None, str | None] | None = None

        self.sent_msg_ids: list[str] = []
        self.ack_msg_ids: set[str] = set()
        self.deliver_msg_ids: set[str] = set()
        self.pull_msg_ids: set[str] = set()
        self.last_offline_msg_total: int | None = None
        self._pull_ack_counter = 0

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

    def _build_msg_body(self, content: str, content_format: str) -> bytes:
        if content_format == "bmessage":
            msg = BMessage()
            msg.contentType = 1
            msg.content = content
            return msg.SerializeToString()
        if content_format == "json":
            return json.dumps({"content": content}, ensure_ascii=False).encode("utf-8")
        return content.encode("utf-8")

    def _gen_msg_id(self) -> str:
        return f"{self.options.account.user_id}_{int(time.time() * 1000)}_{self._next_seq()}_{uuid.uuid4().hex[:6]}"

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

    def send_group_message(
        self,
        content: str,
        msg_type: int = 5,
        encrypt: int = 0,
        content_format: str = "bmessage",
    ) -> str:
        if not self.logged_in:
            raise RuntimeError("not logged in")

        payload = group_pb2.MESGrpChat()
        payload.sGrpId = self.options.group_id
        payload.sFromId = self.options.account.user_id
        payload.nNotifyCount = 0
        payload.sMsgId = self._gen_msg_id()
        payload.msgTime = int(time.time() * 1000)
        payload.encrypt = int(encrypt)
        payload.sContent = self._build_msg_body(content, content_format)
        payload.extend = ""
        payload.msgType = int(msg_type)
        payload.sToId = 0
        payload.encryptVersion = self.options.version
        payload.parentMsgId = ""
        payload.botId = ""

        self._send_packet(CMD_GROUP_CHAT, payload.SerializeToString())
        with self._lock:
            self.sent_msg_ids.append(payload.sMsgId)
        return payload.sMsgId

    def send_batch(
        self,
        batch_count: int,
        content_prefix: str,
        batch_interval_ms: int,
        msg_type: int,
        encrypt: int,
        content_format: str,
    ) -> list[str]:
        sent_ids: list[str] = []
        run_nonce = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"
        for i in range(batch_count):
            msg_ts = int(time.time() * 1000)
            content = f"{content_prefix} | run={run_nonce} | idx={i + 1} | ts={msg_ts}"
            msg_id = self.send_group_message(
                content=content,
                msg_type=msg_type,
                encrypt=encrypt,
                content_format=content_format,
            )
            sent_ids.append(msg_id)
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

    def pull_group_messages(self, group_id: int, count: int = 500, rounds: int = 3, interval_seconds: float = 1.0) -> set[str]:
        with self._lock:
            start_counter = self._pull_ack_counter
        for _ in range(max(1, rounds)):
            req = msg_pb2.MESOfflineMsg()
            req.cmdId = CMD_GROUP_CHAT
            req.sFromId = int(group_id)
            req.sToId = int(self.options.account.user_id)
            req.count = int(count)
            req.sMsgId = self._gen_msg_id()
            self._send_packet(CMD_OFFLINE_MSG, req.SerializeToString())
            time.sleep(max(0.1, interval_seconds))

        deadline = time.time() + 5
        while time.time() < deadline:
            with self._lock:
                if self._pull_ack_counter > start_counter:
                    break
            time.sleep(0.1)

        with self._lock:
            return set(self.pull_msg_ids)

    def reset_metrics(self) -> None:
        with self._lock:
            self.sent_msg_ids = []
            self.ack_msg_ids.clear()
            self.deliver_msg_ids.clear()
            self.pull_msg_ids.clear()
            self.last_offline_msg_total = None
            self._pull_ack_counter = 0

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
                self.login_ack_received = True
                self.last_login_err = int(login_ack.nErr)
                self.logged_in = login_ack.nErr == 0x8000
            elif header.command == CMD_GROUP_CHAT_ACK:
                ack = group_pb2.GroupChatAck()
                ack.ParseFromString(body)
                if ack.errcode == 0x8000:
                    with self._lock:
                        self.ack_msg_ids.add(ack.sMsgId)
            elif header.command == CMD_GROUP_CHAT_DELIVER:
                msg = group_pb2.MESGrpChat()
                msg.ParseFromString(body)
                with self._lock:
                    self.deliver_msg_ids.add(msg.sMsgId)
            elif header.command == CMD_OFFLINE_MSG_ACK:
                ack = msg_pb2.MESOfflineMsgAck()
                ack.ParseFromString(body)
                pulled_ids = []
                for item in ack.msglist:
                    cmd_id = int(item.cmdId)
                    if cmd_id not in (CMD_GROUP_CHAT, CMD_GROUP_CHAT_DELIVER):
                        continue
                    try:
                        grp_msg = group_pb2.MESGrpChat()
                        grp_msg.ParseFromString(item.sMsgData)
                        if int(grp_msg.sGrpId) == int(self.options.group_id) and grp_msg.sMsgId:
                            pulled_ids.append(grp_msg.sMsgId)
                    except Exception:
                        continue
                with self._lock:
                    self._pull_ack_counter += 1
                    self.last_offline_msg_total = int(ack.msgTotal)
                    self.pull_msg_ids.update(pulled_ids)
            elif header.command == CMD_SYSTEM_PONG:
                return
        except Exception:
            return

    def _on_error(self, ws, error):
        self.is_running = False
        self.last_ws_error = str(error)

    def _on_close(self, ws, close_status_code, close_msg):
        self.is_running = False
        self.connected = False
        self.logged_in = False
        self.last_close = (close_status_code, close_msg)

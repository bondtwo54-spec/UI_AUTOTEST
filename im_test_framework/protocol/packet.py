import struct
from dataclasses import dataclass

PREFIX_LEN = 4
HEADER_LEN = 12


@dataclass
class PacketHeader:
    flags: int = 0
    app_id: int = 1
    command: int = 0
    body_len: int = 0
    msg_seq: int = 0


class PacketCodec:
    @staticmethod
    def encode(header: PacketHeader, body: bytes) -> bytes:
        header.body_len = len(body)
        header_bytes = struct.pack(
            ">BBHII",
            int(header.flags),
            int(header.app_id),
            int(header.command),
            int(header.body_len),
            int(header.msg_seq),
        )
        payload = header_bytes + body if body else header_bytes
        return struct.pack(">I", len(payload)) + payload

    @staticmethod
    def decode(binary_message: bytes) -> tuple[PacketHeader, bytes]:
        if len(binary_message) < PREFIX_LEN + HEADER_LEN:
            raise ValueError("invalid message length")
        raw_header = binary_message[PREFIX_LEN : PREFIX_LEN + HEADER_LEN]
        flags, app_id, command, body_len, msg_seq = struct.unpack(">BBHII", raw_header)
        body = binary_message[PREFIX_LEN + HEADER_LEN :]
        return PacketHeader(flags, app_id, command, body_len, msg_seq), body

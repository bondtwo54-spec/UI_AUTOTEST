from dataclasses import dataclass, field


@dataclass
class GroupMessage:
    msg_id: str
    content: str
    msg_type: int
    encrypt: int


@dataclass
class BatchLossReport:
    scene_name: str
    sent_msg_ids: list[str] = field(default_factory=list)
    ack_msg_ids: list[str] = field(default_factory=list)
    deliver_msg_ids: list[str] = field(default_factory=list)

    @property
    def sent_count(self) -> int:
        return len(self.sent_msg_ids)

    @property
    def ack_count(self) -> int:
        return len(set(self.sent_msg_ids) & set(self.ack_msg_ids))

    @property
    def deliver_count(self) -> int:
        return len(set(self.sent_msg_ids) & set(self.deliver_msg_ids))

    @property
    def ack_loss_count(self) -> int:
        return max(0, self.sent_count - self.ack_count)

    @property
    def deliver_loss_count(self) -> int:
        return max(0, self.sent_count - self.deliver_count)

    @property
    def missing_ack_msg_ids(self) -> list[str]:
        ack_set = set(self.ack_msg_ids)
        return [mid for mid in self.sent_msg_ids if mid not in ack_set]

    @property
    def missing_deliver_msg_ids(self) -> list[str]:
        deliver_set = set(self.deliver_msg_ids)
        return [mid for mid in self.sent_msg_ids if mid not in deliver_set]

    def to_dict(self) -> dict:
        return {
            "scene_name": self.scene_name,
            "sent_count": self.sent_count,
            "ack_count": self.ack_count,
            "deliver_count": self.deliver_count,
            "ack_loss_count": self.ack_loss_count,
            "deliver_loss_count": self.deliver_loss_count,
            "sent_msg_ids": self.sent_msg_ids,
            "ack_msg_ids": self.ack_msg_ids,
            "deliver_msg_ids": self.deliver_msg_ids,
            "missing_ack_msg_ids": self.missing_ack_msg_ids,
            "missing_deliver_msg_ids": self.missing_deliver_msg_ids,
        }

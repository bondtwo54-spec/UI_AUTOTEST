import time

from im_test_framework.clients.private_ws_client import PrivateWsClient
from im_test_framework.config import GroupTestConfig
from im_test_framework.models import BatchLossReport


class PrivateLossScenario:
    def __init__(self, config: GroupTestConfig, sender: PrivateWsClient, observer: PrivateWsClient | None = None):
        self.config = config
        self.sender = sender
        self.observer = observer

    def run(self, scene_name: str = "private_batch_loss") -> BatchLossReport:
        self.sender.reset_metrics()
        if self.observer:
            self.observer.reset_metrics()

        sent_msg_ids = self.sender.send_batch(
            batch_count=self.config.batch_count,
            content_prefix=self.config.content_prefix,
            batch_interval_ms=self.config.batch_interval_ms,
            msg_type=self.config.msg_type,
            encrypt=self.config.encrypt,
            content_format=self.config.content_format,
        )

        self.sender.wait_for_ack(sent_msg_ids, timeout_seconds=self.config.ack_wait_seconds)
        time.sleep(1)

        deliver_source = self.observer or self.sender
        deliver_source.wait_for_deliver(sent_msg_ids, timeout_seconds=self.config.deliver_wait_seconds)

        return BatchLossReport(
            scene_name=scene_name,
            sent_msg_ids=list(sent_msg_ids),
            ack_msg_ids=sorted(self.sender.ack_msg_ids),
            deliver_msg_ids=sorted(deliver_source.deliver_msg_ids),
        )

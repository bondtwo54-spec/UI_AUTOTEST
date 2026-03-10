import time

from im_test_framework.clients.channel_ws_client import ChannelWsClient
from im_test_framework.config import GroupTestConfig
from im_test_framework.models import BatchLossReport


class ChannelBulkScenario:
    """Community/channel bulk send scenario."""

    def __init__(self, config: GroupTestConfig, sender: ChannelWsClient, observer: ChannelWsClient | None = None):
        self.config = config
        self.sender = sender
        self.observer = observer

    def run(self, scene_name: str = "channel_batch_send") -> BatchLossReport:
        self.sender.reset_metrics()
        if self.observer:
            self.observer.reset_metrics()

        sent_msg_ids = self.sender.send_batch(
            batch_count=self.config.batch_count,
            content_prefix=self.config.content_prefix,
            batch_interval_ms=self.config.batch_interval_ms,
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

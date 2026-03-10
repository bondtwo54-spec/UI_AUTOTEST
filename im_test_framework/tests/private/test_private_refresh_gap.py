import threading
import time

import allure
import pytest

from im_test_framework.reporting.allure_reporter import attach_report
from im_test_framework.utils.files import write_json


@pytest.mark.private
@pytest.mark.loss
@allure.epic("IM WS Private")
@allure.feature("Refresh")
@allure.story("Reconnect Gap")
@allure.title("私聊刷新重连：缺口消息检测")
@allure.description(
    "发送过程中主动断开观察端并重连，"
    "用于模拟刷新/重进私聊场景，检测重连后是否出现消息缺口。"
)
def test_private_refresh_reconnect_gap(group_test_config, private_sender_client, private_receiver_client):
    private_sender_client.reset_metrics()
    private_receiver_client.reset_metrics()

    disconnect_at = max(1, min(group_test_config.batch_count - 1, group_test_config.batch_count // 2))
    observed = set()
    sent_ids = []

    def _send():
        nonlocal sent_ids
        sent_ids = private_sender_client.send_batch(
            batch_count=group_test_config.batch_count,
            content_prefix=group_test_config.content_prefix,
            batch_interval_ms=group_test_config.batch_interval_ms,
            msg_type=group_test_config.msg_type,
            encrypt=group_test_config.encrypt,
            content_format=group_test_config.content_format,
        )

    t = threading.Thread(target=_send, daemon=True)
    t.start()

    disconnected = False
    reconnected = False

    while t.is_alive():
        observed.update(private_receiver_client.deliver_msg_ids)
        current_sent = len(private_sender_client.sent_msg_ids)
        if (not disconnected) and current_sent >= disconnect_at:
            observed.update(private_receiver_client.deliver_msg_ids)
            private_receiver_client.close()
            disconnected = True
            time.sleep(5)
            private_receiver_client.connect()
            assert private_receiver_client.wait_until_logged_in(timeout_seconds=10)
            reconnected = True
        time.sleep(0.2)

    t.join(timeout=5)

    private_sender_client.wait_for_ack(sent_ids, timeout_seconds=group_test_config.ack_wait_seconds)

    deadline = time.time() + group_test_config.deliver_wait_seconds
    while time.time() < deadline:
        observed.update(private_receiver_client.deliver_msg_ids)
        time.sleep(0.5)
    observed.update(private_receiver_client.deliver_msg_ids)

    sent_set = set(sent_ids)
    ack_set = set(private_sender_client.ack_msg_ids)
    deliver_set = set(observed)

    missing_ack = [m for m in sent_ids if m not in ack_set]
    missing_deliver = [m for m in sent_ids if m not in deliver_set]

    report = {
        "scene": "private_refresh_reconnect_gap",
        "disconnect_at": disconnect_at,
        "reconnected": reconnected,
        "sent_count": len(sent_ids),
        "ack_count": len(sent_set & ack_set),
        "deliver_count": len(sent_set & deliver_set),
        "ack_loss_count": max(0, len(sent_ids) - len(sent_set & ack_set)),
        "deliver_gap_count": max(0, len(sent_ids) - len(sent_set & deliver_set)),
        "missing_ack_msg_ids": missing_ack,
        "missing_deliver_msg_ids": missing_deliver,
    }

    attach_report(report, name="private_refresh_reconnect_gap")
    write_json("artifacts/private_refresh_reconnect_gap.json", report)

    assert reconnected is True
    assert report["ack_loss_count"] == 0, f"private ack missing after reconnect: {missing_ack}"
    assert report["deliver_gap_count"] == 0, f"private refresh gap detected: {missing_deliver}"

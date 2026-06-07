import time

import pytest
import allure

from im_test_framework.reporting.allure_reporter import attach_report
from im_test_framework.utils.files import write_json


@pytest.mark.group
@pytest.mark.loss
@allure.epic("IM WS Group")
@allure.feature("Refresh")
@allure.story("Reconnect Gap")
@allure.title("群聊刷新重连：缺口消息检测")
@allure.description(
    "发送过程中主动断开观察端并重连，"
    "用于模拟刷新/重进群聊场景，检测重连后是否出现消息缺口。"
)
def test_group_refresh_reconnect_gap(group_test_config, sender_client, receiver_client):
    """发送过程中断开观察者并重连，验证是否出现刷新后消息缺口。"""
    sender_client.reset_metrics()
    receiver_client.reset_metrics()

    disconnect_at = max(1, min(group_test_config.batch_count - 1, group_test_config.batch_count // 2))
    observed = set()

    # 发送线程
    sent_ids = []

    def _send():
        nonlocal sent_ids
        sent_ids = sender_client.send_batch(
            batch_count=group_test_config.batch_count,
            content_prefix=group_test_config.content_prefix,
            batch_interval_ms=group_test_config.batch_interval_ms,
            msg_type=group_test_config.msg_type,
            encrypt=group_test_config.encrypt,
            content_format=group_test_config.content_format,
        )

    import threading

    t = threading.Thread(target=_send, daemon=True)
    t.start()

    disconnected = False
    reconnected = False

    while t.is_alive():
        observed.update(receiver_client.deliver_msg_ids)
        current_sent = len(sender_client.sent_msg_ids)
        if (not disconnected) and current_sent >= disconnect_at:
            observed.update(receiver_client.deliver_msg_ids)
            receiver_client.close()
            disconnected = True
            time.sleep(5)
            receiver_client.connect()
            assert receiver_client.wait_until_logged_in(timeout_seconds=10)
            reconnected = True
        time.sleep(0.2)

    t.join(timeout=5)

    sender_client.wait_for_ack(sent_ids, timeout_seconds=group_test_config.ack_wait_seconds)

    deadline = time.time() + group_test_config.deliver_wait_seconds
    while time.time() < deadline:
        observed.update(receiver_client.deliver_msg_ids)
        time.sleep(0.5)

    observed.update(receiver_client.deliver_msg_ids)

    sent_set = set(sent_ids)
    ack_set = set(sender_client.ack_msg_ids)
    deliver_set = set(observed)

    missing_ack = [m for m in sent_ids if m not in ack_set]
    missing_deliver = [m for m in sent_ids if m not in deliver_set]

    report = {
        "scene": "pytest_reconnect_and_pull_gap",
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

    attach_report(report, name="pytest_reconnect_and_pull_gap")
    write_json("artifacts/pytest_reconnect_and_pull_gap.json", report)

    assert reconnected is True
    assert report["deliver_gap_count"] == 0, f"refresh gap detected: {missing_deliver}"

import allure
import pytest

from im_test_framework.reporting.allure_reporter import attach_report
from im_test_framework.scenarios.channel_bulk_scenario import ChannelBulkScenario
from im_test_framework.utils.files import write_json


@pytest.mark.channel
@pytest.mark.loss
@allure.epic("IM WS Channel")
@allure.feature("Loss")
@allure.story("Deliver Completeness")
@allure.title("社群批量发送：观察端下发完整性校验")
@allure.description(
    "发送端批量发社群消息，观察端在线接收，"
    "验证社群下发 RADIO_CHAT_DELIVER(0x3004) 与发送条数一致。"
)
def test_channel_batch_deliver_with_observer(group_test_config, channel_sender_client, channel_receiver_client):
    scenario = ChannelBulkScenario(
        config=group_test_config,
        sender=channel_sender_client,
        observer=channel_receiver_client,
    )
    report = scenario.run(scene_name="channel_batch_deliver_with_observer")

    attach_report(report.to_dict(), name="channel_batch_deliver_with_observer")
    write_json("artifacts/channel_batch_deliver_with_observer.json", report.to_dict())

    ack_err_snapshot = dict(channel_sender_client.ack_errcodes)
    non_success_err = {k: v for k, v in ack_err_snapshot.items() if v != 0x8000}
    diag = {
        "ack_total_seen": len(ack_err_snapshot),
        "ack_success_count": len(channel_sender_client.ack_msg_ids),
        "ack_non_success_count": len(non_success_err),
        "ack_non_success_top10": list(non_success_err.items())[:10],
    }
    attach_report(diag, name="channel_batch_deliver_diagnostics")

    assert report.sent_count == group_test_config.batch_count
    assert report.ack_loss_count == 0, (
        f"missing ack: {report.missing_ack_msg_ids}; "
        f"ack_diag={diag}"
    )
    assert report.deliver_loss_count == 0, f"missing deliver: {report.missing_deliver_msg_ids}"

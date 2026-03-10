import allure
import pytest

from im_test_framework.reporting.allure_reporter import attach_report
from im_test_framework.scenarios.private_loss_scenario import PrivateLossScenario
from im_test_framework.utils.files import write_json


@pytest.mark.private
@pytest.mark.loss
@allure.epic("IM WS Private")
@allure.feature("Loss")
@allure.story("ACK Completeness")
@allure.title("私聊批量发送：ACK完整性校验")
@allure.description(
    "发送端批量发私聊消息后，验证每条消息都收到 MES_CHAT_ACK(0x1002)。"
)
def test_private_batch_loss_core(group_test_config, private_sender_client):
    scenario = PrivateLossScenario(config=group_test_config, sender=private_sender_client)
    report = scenario.run(scene_name="private_batch_loss_core")

    attach_report(report.to_dict(), name="private_batch_loss_core")
    write_json("artifacts/private_batch_loss_core.json", report.to_dict())

    assert report.sent_count == group_test_config.batch_count
    assert report.ack_loss_count == 0, f"missing ack: {report.missing_ack_msg_ids}"


@pytest.mark.private
@pytest.mark.loss
@allure.epic("IM WS Private")
@allure.feature("Loss")
@allure.story("Deliver Completeness")
@allure.title("私聊批量发送：观察端下发完整性校验")
@allure.description(
    "发送端批量发私聊消息，观察端在线接收，"
    "验证私聊下发 MES_CHAT_DELIVER(0x1004) 与发送条数一致。"
)
def test_private_batch_deliver_with_observer(group_test_config, private_sender_client, private_receiver_client):
    scenario = PrivateLossScenario(
        config=group_test_config,
        sender=private_sender_client,
        observer=private_receiver_client,
    )
    report = scenario.run(scene_name="private_batch_deliver_with_observer")

    attach_report(report.to_dict(), name="private_batch_deliver_with_observer")
    write_json("artifacts/private_batch_deliver_with_observer.json", report.to_dict())

    assert report.sent_count == group_test_config.batch_count
    assert report.ack_loss_count == 0, f"missing ack: {report.missing_ack_msg_ids}"
    assert report.deliver_loss_count == 0, f"missing deliver: {report.missing_deliver_msg_ids}"

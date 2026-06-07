import pytest
import allure

from im_test_framework.reporting.allure_reporter import attach_report
from im_test_framework.scenarios.group_loss_scenario import GroupLossScenario
from im_test_framework.utils.files import write_json


@pytest.mark.group
@pytest.mark.loss
@allure.epic("IM WS Group")
@allure.feature("Loss")
@allure.story("Deliver Completeness")
@allure.title("群聊批量发送：观察端下发完整性校验")
@allure.description(
    "发送端批量发群消息，观察端在线接收，"
    "验证群下发 MES_GRPCHAT_DELIVER(0x2004) 与发送条数一致。"
)
def test_group_batch_deliver_with_observer(group_test_config, sender_client, receiver_client):
    """端到端断言：观察账号应收到全部群下发(0x2004)。"""
    scenario = GroupLossScenario(
        config=group_test_config,
        sender=sender_client,
        observer=receiver_client,
    )
    report = scenario.run(scene_name="group_batch_deliver_with_observer")

    attach_report(report.to_dict(), name="group_batch_deliver_with_observer")
    write_json("artifacts/group_batch_deliver_with_observer.json", report.to_dict())

    assert report.sent_count == group_test_config.batch_count
    assert report.ack_loss_count == 0, f"missing ack: {report.missing_ack_msg_ids}"
    assert report.deliver_loss_count == 0, f"missing deliver: {report.missing_deliver_msg_ids}"

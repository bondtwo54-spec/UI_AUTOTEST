import time
import json
from pathlib import Path

import allure
import pytest

from im_test_framework.clients.group_ws_client import GroupClientOptions, GroupWsClient
from im_test_framework.config import GroupTestConfig
from im_test_framework.reporting.allure_reporter import attach_report
from im_test_framework.scenarios.group_loss_scenario import GroupLossScenario
from im_test_framework.utils.files import write_json


DEFAULT_TARGET_GROUP_IDS = [
    7428718180144034030,  # 自动化测试1
    5318970365184667108,  # 自动化测试2
    5364314957934938082,  # 自动化测试3
    7194481731350112835,  # 自动化测试4
]
REQUIRED_SENDER_USER_ID = 7456138346995606073
CASE_DATA_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "case_data"
    / "group"
    / "multi_group_loss_sequential.json"
)


def _load_target_group_ids() -> list[int]:
    if not CASE_DATA_FILE.exists():
        return list(DEFAULT_TARGET_GROUP_IDS)
    try:
        payload = json.loads(CASE_DATA_FILE.read_text(encoding="utf-8"))
        value = payload.get("target_group_ids", [])
        ids = [int(v) for v in value if str(v).strip()]
        if ids:
            return ids
    except Exception:
        pass
    return list(DEFAULT_TARGET_GROUP_IDS)


def _build_group_config(base: GroupTestConfig, group_id: int, content_prefix: str) -> GroupTestConfig:
    return GroupTestConfig(
        ws_url=base.ws_url,
        group_id=group_id,
        sender=base.sender,
        receiver=base.receiver,
        batch_count=base.batch_count,
        batch_interval_ms=base.batch_interval_ms,
        ack_wait_seconds=base.ack_wait_seconds,
        deliver_wait_seconds=base.deliver_wait_seconds,
        content_prefix=content_prefix,
        content_format=base.content_format,
        msg_type=base.msg_type,
        encrypt=base.encrypt,
    )


@pytest.mark.group
@pytest.mark.loss
@pytest.mark.bulk
@allure.epic("IM WS Group")
@allure.feature("Loss")
@allure.story("Multi Group Sequential")
@allure.title("多群顺序批量发送：4个群下发完整性校验")
@allure.description(
    "同一发送账号在4个群中依次批量发送消息，逐群校验 ACK(0x2002) 与群下发(0x2004) 完整性，"
    "用于复现多群并行使用场景下潜在卡顿/缺失问题。"
)
def test_group_batch_loss_multi_group_sequential(group_test_config):
    target_group_ids = _load_target_group_ids()

    if not group_test_config.receiver:
        pytest.skip("receiver not configured; pass --receiver-user-id/--receiver-token or set profile")

    if int(group_test_config.sender.user_id) != REQUIRED_SENDER_USER_ID:
        pytest.fail(
            f"sender_user_id mismatch: expected={REQUIRED_SENDER_USER_ID}, actual={group_test_config.sender.user_id}"
        )

    allure.dynamic.parameter("target_group_ids", ",".join(str(gid) for gid in target_group_ids))
    allure.dynamic.parameter("groups_count", str(len(target_group_ids)))

    started_at = int(time.time() * 1000)
    per_group_reports: list[dict] = []
    failed_groups: list[dict] = []

    for group_id in target_group_ids:
        sender = GroupWsClient(
            name=f"multi_sender_{group_id}",
            options=GroupClientOptions(
                ws_url=group_test_config.ws_url,
                account=group_test_config.sender,
                group_id=group_id,
            ),
        )
        observer = GroupWsClient(
            name=f"multi_observer_{group_id}",
            options=GroupClientOptions(
                ws_url=group_test_config.ws_url,
                account=group_test_config.receiver,
                group_id=group_id,
            ),
        )

        scene_name = f"group_multi_group_{group_id}"
        case_prefix = f"{group_test_config.content_prefix}|gid={group_id}"
        case_result = {
            "group_id": group_id,
            "scene_name": scene_name,
            "status": "unknown",
        }

        try:
            sender.connect()
            observer.connect()

            sender_ok = sender.wait_until_logged_in(timeout_seconds=10)
            observer_ok = observer.wait_until_logged_in(timeout_seconds=10)
            if not sender_ok or not observer_ok:
                case_result["status"] = "login_failed"
                case_result["sender_login_ok"] = sender_ok
                case_result["observer_login_ok"] = observer_ok
                case_result["sender_last_login_err"] = sender.last_login_err
                case_result["observer_last_login_err"] = observer.last_login_err
                failed_groups.append(case_result)
                per_group_reports.append(case_result)
                continue

            group_case_config = _build_group_config(
                base=group_test_config,
                group_id=group_id,
                content_prefix=case_prefix,
            )
            report = GroupLossScenario(
                config=group_case_config,
                sender=sender,
                observer=observer,
            ).run(scene_name=scene_name)

            case_result.update(report.to_dict())
            case_result["status"] = (
                "passed"
                if report.ack_loss_count == 0 and report.deliver_loss_count == 0
                else "failed"
            )
            per_group_reports.append(case_result)
            attach_report(case_result, name=f"group_multi_report_{group_id}")

            if case_result["status"] != "passed":
                failed_groups.append(
                    {
                        "group_id": group_id,
                        "ack_loss_count": report.ack_loss_count,
                        "deliver_loss_count": report.deliver_loss_count,
                        "missing_ack_msg_ids": report.missing_ack_msg_ids,
                        "missing_deliver_msg_ids": report.missing_deliver_msg_ids,
                    }
                )
        finally:
            observer.close()
            sender.close()

    summary = {
        "scene_name": "group_batch_loss_multi_group_sequential",
        "sender_user_id": int(group_test_config.sender.user_id),
        "receiver_user_id": int(group_test_config.receiver.user_id),
        "target_group_ids": target_group_ids,
        "groups_total": len(target_group_ids),
        "groups_passed": len(target_group_ids) - len(failed_groups),
        "groups_failed": len(failed_groups),
        "batch_count_per_group": int(group_test_config.batch_count),
        "batch_interval_ms": int(group_test_config.batch_interval_ms),
        "ack_wait_seconds": int(group_test_config.ack_wait_seconds),
        "deliver_wait_seconds": int(group_test_config.deliver_wait_seconds),
        "per_group_reports": per_group_reports,
        "failed_groups": failed_groups,
        "started_at_ms": started_at,
        "finished_at_ms": int(time.time() * 1000),
    }

    attach_report(summary, name="group_multi_group_loss_summary")
    write_json("artifacts/group_multi_group_loss_summary.json", summary)

    assert not failed_groups, f"multi-group loss detected: {failed_groups}"

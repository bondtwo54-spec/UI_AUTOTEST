import json


def attach_report(report_dict: dict, name: str = "loss_report") -> None:
    try:
        import allure

        allure.attach(
            json.dumps(report_dict, ensure_ascii=False, indent=2),
            name=name,
            attachment_type=allure.attachment_type.JSON,
        )
    except Exception:
        return

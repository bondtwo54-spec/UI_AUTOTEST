import pytest
import allure


@pytest.mark.group
@pytest.mark.smoke
@allure.epic("IM WS Group")
@allure.feature("Smoke")
@allure.story("Login")
@allure.title("群聊登录冒烟：发送端账号可成功登录WS")
@allure.description(
    "验证发送端账号可以完成 WS 建连与 IM 登录，"
    "用于快速确认测试环境、token、账号状态是否正常。"
)
def test_group_login_smoke(sender_client):
    assert sender_client.logged_in is True

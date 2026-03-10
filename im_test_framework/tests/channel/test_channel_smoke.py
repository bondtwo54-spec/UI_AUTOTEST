import allure
import pytest


@pytest.mark.channel
@pytest.mark.smoke
@allure.epic("IM WS Channel")
@allure.feature("Smoke")
@allure.story("Login")
@allure.title("社群登录冒烟：发送端账号可成功登录WS")
@allure.description(
    "验证发送端账号可以完成社群场景的 WS 建连与 IM 登录，"
    "用于快速确认社群用例运行环境正常。"
)
def test_channel_login_smoke(channel_sender_client):
    assert channel_sender_client.logged_in is True

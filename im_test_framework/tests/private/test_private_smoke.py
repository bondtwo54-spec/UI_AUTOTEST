import allure
import pytest


@pytest.mark.private
@pytest.mark.smoke
@allure.epic("IM WS Private")
@allure.feature("Smoke")
@allure.story("Login")
@allure.title("私聊登录冒烟：发送端账号可成功登录WS")
@allure.description(
    "验证私聊发送端账号可以完成 WS 建连与 IM 登录，"
    "用于快速确认私聊测试环境和账号状态。"
)
def test_private_login_smoke(private_sender_client):
    assert private_sender_client.logged_in is True

"""
登录页面
封装云校园App登录相关操作
"""
from mobile_automation_framework.core.base_page import BasePage, ElementLocator
from mobile_automation_framework.core.base_page import BasePage, ElementLocator


class CloudRestorePage(BasePage):
    """登录页面"""

    # 页面元素定位器
    NEXT_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/tv_next", "下一步")
    PASSWORD_INPUT = ElementLocator.id("com.wgyq.cloudcampus:id/et_password", "密码输入框")
    LOGIN_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/bt_phoneLogin", "登录按钮")
    CLOSE_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/icon_close", "关闭按钮")

    # 错误提示（根据实际页面可能需要调整）
    ERROR_MESSAGE = ElementLocator.id("com.wgyq.cloudcampus:id/tv_error", "错误提示")

    def input_phone(self, phone: str) -> 'LoginPage':
        """输入手机号"""
        self.step_logger.step(f"输入手机号: {phone}")
        self.send_keys(self.PHONE_INPUT, phone)
        return self

    def input_password(self, password: str) -> 'LoginPage':
        """输入密码"""
        self.step_logger.step("输入密码")
        self.send_keys(self.PASSWORD_INPUT, password)
        return self

    def click_next(self) -> 'CloudRestorePage':
        """点击登录按钮"""
        self.click(self.NEXT_BUTTON)
        return self

    def click_close(self) -> 'LoginPage':
        """点击关闭按钮"""
        self.click(self.CLOSE_BUTTON)
        return self

    def login(self, phone: str, password: str) -> 'LoginPage':
        """完整登录流程"""
        return (self
                .input_phone(phone)
                .input_password(password)
                .click_login())

    def is_on_cloud_restore_page(self) -> bool:
        """检查是否在登录页面"""
        return self.is_element_exist(self.NEXT_BUTTON, timeout=3)

    def get_error_message(self) -> str:
        """获取错误提示"""
        if self.is_element_exist(self.ERROR_MESSAGE, timeout=3):
            return self.get_text(self.ERROR_MESSAGE)
        return ""

    def is_error_displayed(self) -> bool:
        """检查错误提示是否显示"""
        return self.is_element_exist(self.ERROR_MESSAGE, timeout=3)

    def is_login_success(self, timeout: int = 10) -> bool:
        """验证是否登录成功"""
        # 等待我的页面出现
        if self.wait_for_element(self.NEXT_BUTTON, timeout=timeout):
            return True
        return False

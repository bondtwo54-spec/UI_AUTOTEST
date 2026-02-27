"""
登录功能测试用例
测试云校园App登录功能
"""
import pytest
import time
from mobile_automation_framework.drivers.driver_manager import create_driver, get_driver_manager
from mobile_automation_framework.pages.login_page import LoginPage
from mobile_automation_framework.pages.home_page import HomePage
from mobile_automation_framework.core.test_runner import testcase


class TestLogin:
    """登录测试类"""

    # 测试数据
    TEST_PHONE = "17600000001"
    TEST_PASSWORD = "123456"
    MAIN_ACTIVITY = "com.mosant.mosantim.module.home.MainActivity"

    @pytest.fixture(scope="class")
    def driver(self):
        """测试前置：创建驱动"""
        driver = create_driver(platform="android")
        yield driver
        # 测试后置：关闭驱动
        get_driver_manager().quit_all()

    @pytest.fixture
    def login_page(self, driver):
        """登录页面对象"""
        return LoginPage(driver)

    @pytest.fixture
    def home_page(self, driver):
        """首页页面对象"""
        return HomePage(driver)

    @testcase(tags=["login", "smoke", "positive"])
    def test_login_success(self, login_page, home_page):
        """测试正常登录流程"""
        # 检查当前是否在登录页面
        if login_page.is_on_login_page():
            # 执行登录
            login_page.login(self.TEST_PHONE, self.TEST_PASSWORD)
            time.sleep(3)  # 等待页面跳转

        # 验证登录成功：检查当前Activity
        current_activity = home_page.get_current_activity()
        assert current_activity == self.MAIN_ACTIVITY, f"登录后未跳转到主页面，当前Activity: {current_activity}"

        # 获取页面元素信息（调试用）
        elements_info = home_page.get_page_elements_info()
        print(f"\n===== 登录后页面元素 =====")
        for element_id, text in list(elements_info.items())[:10]:  # 只打印前10个
            print(f"ID: {element_id} | 文本: {text}")

    @testcase(tags=["login", "positive"])
    def test_close_popup(self, login_page, home_page):
        """测试关闭弹窗"""
        # 如果有关闭按钮则点击
        if home_page.is_close_button_exist():
            home_page.click_close()
            time.sleep(1)
            print("已点击关闭按钮")

    @testcase(tags=["login", "negative"])
    def test_login_wrong_password(self, login_page):
        """测试错误密码登录"""
        # 确保在登录页面
        if login_page.is_on_login_page():
            login_page.login(self.TEST_PHONE, "wrongpassword")
            time.sleep(2)
            # 验证错误提示
            if login_page.is_error_displayed():
                error_msg = login_page.get_error_message()
                print(f"错误提示: {error_msg}")

    @testcase(tags=["login", "negative"])
    def test_login_empty_phone(self, login_page):
        """测试空手机号登录"""
        if login_page.is_on_login_page():
            login_page.input_password(self.TEST_PASSWORD).click_login()
            time.sleep(2)
            # 应该显示错误提示
            print(f"空手机号错误提示存在: {login_page.is_error_displayed()}")


# 独立运行示例（不依赖pytest）
def run_login_test():
    """独立运行登录测试"""
    driver = None
    try:
        # 创建驱动
        driver = create_driver(platform="android")

        # 创建页面对象
        login_page = LoginPage(driver)
        home_page = HomePage(driver)

        # 检查当前Activity
        current_activity = driver.current_activity
        print(f"===== 当前页面信息 =====")
        print(f"当前页面Activity: {current_activity}")
        print(f"当前App包名: {driver.current_package}\n")

        # 如果不在主页面，执行登录
        if current_activity != "com.mosant.mosantim.module.home.MainActivity":
            if login_page.is_on_login_page():
                print("检测到登录页面，开始登录...")
                login_page.login("17600000001", "123456")
                time.sleep(3)
            else:
                print(f"未知页面: {current_activity}")
                return

        # 获取页面元素信息
        print("===== 当前页面所有控件ID及对应文本 =====")
        elements_info = home_page.get_page_elements_info()
        for idx, (element_id, text) in enumerate(elements_info.items(), 1):
            print(f"{idx}. ID: {element_id} | 文本: {text}")

        print(f"\n===== 统计信息 =====")
        print(f"总计获取到 {len(elements_info)} 个不重复的控件ID")

        # 点击关闭按钮
        if home_page.is_close_button_exist():
            home_page.click_close()
            print("\n已点击关闭按钮")

    except Exception as e:
        print(f"测试执行失败: {str(e)}")
        raise

    finally:
        # 确保driver正常退出
        if driver:
            get_driver_manager().quit_all()
            print("\n已关闭Appium驱动连接")


if __name__ == "__main__":
    run_login_test()

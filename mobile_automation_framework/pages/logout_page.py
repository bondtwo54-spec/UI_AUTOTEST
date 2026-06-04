"""
首页页面
封装云校园App主页相关操作
"""
from selenium.webdriver.common.by import By

from mobile_automation_framework.core.base_page import BasePage, ElementLocator


class LogoutPage(BasePage):
    """首页"""

    # 页面元素定位器（根据实际页面元素调整）
    CLOSE_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/icon_close", "关闭/返回按钮")

    # 底部导航（根据实际页面调整）
    NAV_HOME = ElementLocator.xpath("//android.widget.TextView[@text='首页']", "首页导航")
    NAV_DISCOVER = ElementLocator.xpath("//android.widget.TextView[@text='发现']", "发现导航")
    NAV_MESSAGE = ElementLocator.xpath("//android.widget.TextView[@text='消息']", "消息导航")
    NAV_PROFILE = ElementLocator.xpath("//android.widget.TextView[@text='我的']", "我的导航")
    MY_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/rlMine", "我的按钮")
    WITHDRAW_BUTTON  = ElementLocator.xpath("//android.widget.TextView[@text =‘提现’]", "提现")
    SETTINGS_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/imgSetting", "齿轮/设置按钮")
    SETTINGS_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/imgSetting", "齿轮/设置按钮")
    SETTINGS_PROFILE = ElementLocator.xpath("//android.widget.TextView[@resource-id=‘com.wgyq.cloudcampus:id/titleBarLeftTitle’]", "设置页面")
    USERPHONE_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/tv_userphone", "手机号按钮")
    USERPHONE_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/tv_userphone", "手机号按钮")
    LOGOUT_PROFILE= ElementLocator.xpath("//android.widget.TextView[@resource-id=‘com.wgyq.cloudcampus:id/titleBarLeftTitle’]", "设置页面")
    EXIT_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/exit", "退出按钮")


    # 各种弹框关闭按钮定位器
    CLOSE_BUTTONS = [
        (By.ID, "com.wgyq.cloudcampus:id/tvButton1"),
        (By.ID, "com.wgyq.cloudcampus:id/tvButton2")


    ]
    #(By.XPATH, "//android.widget.ImageView[@clickable='true']"),
    #(By.XPATH, "//*[@text='关闭' or @text='跳过' or @text='取消' or @text='知道了']"),

    def is_popup_present(self):
        """检查是否有弹框"""
        for locator in self.CLOSE_BUTTONS:
            if self.is_element_present(locator, timeout=2):
                return True
        return False

    def close_popup(self, max_attempts=3):
        """
        关闭当前弹框
        返回: True 如果成功关闭了弹框
        """
        for attempt in range(max_attempts):
            for locator in self.CLOSE_BUTTONS:
                try:
                    if self.is_element_present(locator, timeout=2):
                        self.click(locator, timeout=3)
                        print(f"✓ 已关闭弹框（使用定位器: {locator}）")
                        return True
                except:
                    continue

            # 尝试使用返回键关闭
            try:
                self.back()
                print("✓ 使用返回键关闭弹框")
                return True
            except:
                pass

            # 尝试点击空白区域
            try:
                size = self.driver.get_window_size()
                self.tap_coordinate(size['width'] // 2, size['height'] // 3)
                print("✓ 点击空白区域关闭弹框")
                return True
            except:
                pass

        return False

    # def handle_all_popups(self, max_popups=5):
    #     """
    #     处理所有连续弹框
    #     返回: 处理的弹框数量
    #     """
    #     popup_count = 0
    #     for _ in range(max_popups):
    #         if self.is_popup_present():
    #             if self.close_popup():
    #                 popup_count += 1
    #                 import time
    #                 time.sleep(1)  # 等待下一个弹框
    #             else:
    #                 break
    #         else:
    #             break
    #
    #     if popup_count > 0:
    #         print(f"✓ 共处理了 {popup_count} 个弹框")
    #     else:
    #         print("✓ 未检测到弹框")
    #
    #     return popup_count
    def handle_all_popups(self, max_popups=5):
        """
        处理所有连续弹框
        返回: 处理的弹框数量
        """
        import time
        popup_count = 0

        for i in range(max_popups):
            # 每次循环都重新检查当前弹框的按钮
            first_dialog_title = (By.XPATH, "//android.widget.TextView[@text='确定退出登录？']")
            if self.is_element_present(first_dialog_title, timeout=2):
                self.click((By.ID, "com.wgyq.cloudcampus:id/tvButton1"))
                print(f"✓ 处理弹框 {i + 1}: 点击确认/去设置")
                popup_count += 1
                time.sleep(1)
                continue
            second_dialog_title = (By.XPATH, "//android.widget.TextView[@text='悬浮窗权限']")
            if self.is_element_present(second_dialog_title, timeout=2):
                self.click((By.ID, "com.wgyq.cloudcampus:id/tvButton2"))
                print(f"✓ 处理弹框 {i + 1}: 点击取消")
                popup_count += 1
                time.sleep(1)
                continue

            # 没有更多弹框，退出循环
            break

        print(f"✓ 共处理了 {popup_count} 个弹框")
        return popup_count

    def click_close(self) -> 'HomePage':
        """点击关闭按钮"""
        self.click(self.CLOSE_BUTTON)
        return self

    def is_close_button_exist(self) -> bool:
        """检查关闭按钮是否存在"""
        return self.is_element_exist(self.CLOSE_BUTTON, timeout=3)

    def get_current_activity(self) -> str:
        """获取当前页面Activity"""
        return self.driver.current_activity

    def switch_to_tab(self, tab_name: str) -> 'HomePage':
        """切换底部导航标签"""
        tab_map = {
            "home": self.NAV_HOME,
            "discover": self.NAV_DISCOVER,
            "message": self.NAV_MESSAGE,
            "profile": self.NAV_PROFILE,
        }

        locator = tab_map.get(tab_name.lower())
        if locator:
            self.click(locator)
        return self

    def swipe_to_refresh(self) -> 'HomePage':
        """下拉刷新"""
        self.swipe_down()
        return self

    def load_more(self) -> 'HomePage':
        """上拉加载更多"""
        self.swipe_up()
        return self

    def get_page_elements_info(self) -> dict:
        """
        获取当前页面所有控件ID及对应文本
        返回: {element_id: element_text}
        """
        from appium.webdriver.common.appiumby import AppiumBy

        elements_info = {}
        elements_with_id = self.driver.find_elements(
            AppiumBy.XPATH,
            "//*[@resource-id]"
        )

        for element in elements_with_id:
            try:
                element_id = element.get_attribute("resource-id")
                element_text = element.get_attribute("text") or "无文本"
                if element_id and element_id not in elements_info:
                    elements_info[element_id] = element_text
            except Exception:
                continue

        return elements_info

    def wait_for_page_loaded(self, timeout=10):
        """等待我的页面加载完成"""
        self.find_element(self.AVATAR_IMAGE, timeout)
        print("✓ 我的页面加载完成")
        return self

    def is_on_setting_page(self) -> bool:
        """检查是否在首页/我的页面"""
        # 检查我的按钮
        if self.is_element_exist(self.SETTINGS_PROFILE, timeout=3):
            self.logger.info("✓ 在设置页面")
            return True

        # 检查底部导航"我的"标签
        if self.is_element_exist(self.NAV_PROFILE, timeout=2):
            self.logger.info("✓ 找到底部导航'我的'标签")
            return True
        return False
    def click_exit(self) -> 'LogoutPage':
        """点击关闭按钮"""
        if self.is_element_exist(self.EXIT_BUTTON, timeout=2):
            self.logger.info("✓ 找到'退出'按钮")
            self.click(self.EXIT_BUTTON)
        return self





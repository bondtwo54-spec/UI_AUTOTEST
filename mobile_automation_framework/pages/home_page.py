"""
首页页面
封装云校园App主页相关操作
"""
from mobile_automation_framework.core.base_page import BasePage, ElementLocator


class HomePage(BasePage):
    """首页"""

    # 页面元素定位器（根据实际页面元素调整）
    CLOSE_BUTTON = ElementLocator.id("com.wgyq.cloudcampus:id/icon_close", "关闭/返回按钮")

    # 底部导航（根据实际页面调整）
    NAV_HOME = ElementLocator.xpath("//android.widget.TextView[@text='首页']", "首页导航")
    NAV_DISCOVER = ElementLocator.xpath("//android.widget.TextView[@text='发现']", "发现导航")
    NAV_MESSAGE = ElementLocator.xpath("//android.widget.TextView[@text='消息']", "消息导航")
    NAV_PROFILE = ElementLocator.xpath("//android.widget.TextView[@text='我的']", "我的导航")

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

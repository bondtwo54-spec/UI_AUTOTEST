"""
首页功能测试用例示例
"""
import pytest
from mobile_automation_framework.drivers.driver_manager import create_driver, get_driver_manager
from mobile_automation_framework.pages.home_page import HomePage
from mobile_automation_framework.core.test_runner import testcase


class TestHome:
    """首页测试类"""
    
    @pytest.fixture(scope="class")
    def driver(self):
        """测试前置"""
        driver = create_driver(platform="android")
        yield driver
        get_driver_manager().quit_all()
    
    @pytest.fixture
    def home_page(self, driver):
        """首页面对象"""
        return HomePage(driver)
    
    @testcase(tags=["home", "smoke"])
    def test_home_display(self, home_page):
        """测试首页显示"""
        # 验证关键元素存在
        assert home_page.is_element_exist(home_page.SEARCH_BOX)
        assert home_page.is_element_exist(home_page.USER_AVATAR)
    
    @testcase(tags=["home", "search"])
    def test_search_function(self, home_page):
        """测试搜索功能"""
        home_page.search("测试关键词")
        # 验证搜索结果页面
    
    @testcase(tags=["home", "navigation"])
    def test_tab_navigation(self, home_page):
        """测试底部导航切换"""
        home_page.switch_to_tab("discover")
        home_page.sleep(1)
        home_page.switch_to_tab("message")
        home_page.sleep(1)
        home_page.switch_to_tab("profile")
    
    @testcase(tags=["home", "gesture"])
    def test_swipe_refresh(self, home_page):
        """测试下拉刷新"""
        home_page.swipe_to_refresh()
        home_page.sleep(2)  # 等待刷新完成
    
    @testcase(tags=["home", "gesture"])
    def test_load_more(self, home_page):
        """测试上拉加载更多"""
        home_page.load_more()
        home_page.sleep(2)  # 等待加载完成

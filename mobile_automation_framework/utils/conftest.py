# mobile_automation_framework/conftest.py
import pytest
import time


@pytest.fixture(scope="session")
def driver():
    """会话级别的驱动"""
    from mobile_automation_framework.drivers.driver_manager import create_driver, get_driver_manager
    driver = create_driver(platform="android")
    yield driver
    get_driver_manager().quit_all()


@pytest.fixture
def login_page(driver):
    from mobile_automation_framework.pages.login_page import LoginPage
    return LoginPage(driver)


@pytest.fixture
def home_page(driver):
    from mobile_automation_framework.pages.home_page import HomePage
    return HomePage(driver)


@pytest.fixture
def setting_page(driver):
    from pages.setting_page import SettingPage
    return SettingPage(driver)


@pytest.fixture
def logout_page(driver):
    from pages.logout_page import LogoutPage
    return LogoutPage(driver)


@pytest.fixture
def logged_in_driver(driver, login_page):
    """已登录的驱动"""
    login_page.login("13511110001", "qwer1234")
    time.sleep(3)
    return driver
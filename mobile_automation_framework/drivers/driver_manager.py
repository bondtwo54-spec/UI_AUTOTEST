"""
设备驱动管理器
支持Android和iOS双平台，自动重连，多设备管理
"""
import time
from typing import Optional, Dict, Any
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from ..config.settings import get_config, ConfigManager
from ..utils.logger import get_logger, StepLogger
from ..hooks.hook_manager import hook_manager, HookPoint


class DriverManager:
    """
    驱动管理器
    负责Appium驱动的创建、管理和销毁
    """

    _instance: Optional['DriverManager'] = None
    _drivers: Dict[str, webdriver.Remote] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.config = get_config()
        self.logger = get_logger()
        self.step_logger = StepLogger(self.logger)
        self._current_driver: Optional[webdriver.Remote] = None
        self._initialized = True

    def create_driver(self,
                      platform: str = "android",
                      capabilities: Optional[Dict[str, Any]] = None,
                      device_id: Optional[str] = None) -> webdriver.Remote:
        """
        创建驱动实例

        Args:
            platform: 平台类型 (android/ios)
            capabilities: 自定义capability配置
            device_id: 设备标识

        Returns:
            webdriver.Remote: Appium驱动实例
        """
        # 执行前置Hook
        ctx = hook_manager.execute(HookPoint.BEFORE_DRIVER_INIT,
                                   platform=platform,
                                   capabilities=capabilities)
        if ctx.cancelled and ctx.result:
            return ctx.result

        self.step_logger.step(f"创建 {platform.upper()} 驱动")

        try:
            # 构建capabilities
            if capabilities:
                caps = capabilities.copy()
            else:
                caps = self._build_capabilities(platform)

            # 设置设备标识
            if device_id:
                caps['udid'] = device_id

            # ========== 添加 Android 配置，跳过 Appium Settings 安装 ==========
            if platform.lower() == "android":
                # 跳过设备初始化
                caps['skipDeviceInitialization'] = True
                caps['skipServerInstallation'] = True
                # 禁用 Unicode 键盘
                caps['unicodeKeyboard'] = False
                caps['resetKeyboard'] = False
                # W3C 格式的配置
                caps['appium:skipDeviceInitialization'] = True
                caps['appium:unicodeKeyboard'] = False
                caps['appium:resetKeyboard'] = False
            # ==================================================================

            self.logger.debug(f"Capabilities: {caps}")

            # 创建Options
            if platform.lower() == "android":
                options = UiAutomator2Options()
            elif platform.lower() == "ios":
                options = XCUITestOptions()
            else:
                raise ValueError(f"不支持的平台: {platform}")

            # 加载capabilities
            options.load_capabilities(caps)

            # 创建驱动
            server_url = self.config.appium.server_url
            self.logger.info(f"连接Appium服务器: {server_url}")

            driver = webdriver.Remote(
                command_executor=server_url,
                options=options
            )

            # 设置隐式等待
            driver.implicitly_wait(self.config.test.implicit_wait)

            # 存储驱动
            driver_key = device_id or platform
            self._drivers[driver_key] = driver
            self._current_driver = driver

            self.step_logger.info(f"驱动创建成功: {driver_key}")

            # 执行后置Hook
            hook_manager.execute(HookPoint.AFTER_DRIVER_INIT,
                                 driver=driver,
                                 platform=platform)

            return driver

        except Exception as e:
            self.logger.error(f"驱动创建失败: {e}")
            raise

    def _build_capabilities(self, platform: str) -> Dict[str, Any]:
        """构建平台特定的capabilities"""
        if platform.lower() == "android":
            return self.config.android.to_dict()
        elif platform.lower() == "ios":
            return self.config.ios.to_dict()
        else:
            raise ValueError(f"不支持的平台: {platform}")

    def get_driver(self, device_id: Optional[str] = None) -> Optional[webdriver.Remote]:
        """
        获取驱动实例

        Args:
            device_id: 设备标识，None则返回当前驱动

        Returns:
            webdriver.Remote: 驱动实例
        """
        if device_id:
            return self._drivers.get(device_id)
        return self._current_driver

    def switch_driver(self, device_id: str):
        """切换当前驱动"""
        if device_id in self._drivers:
            self._current_driver = self._drivers[device_id]
            self.logger.info(f"切换到驱动: {device_id}")
        else:
            raise ValueError(f"驱动不存在: {device_id}")

    def quit_driver(self, device_id: Optional[str] = None):
        """
        关闭驱动

        Args:
            device_id: 设备标识，None则关闭当前驱动
        """
        driver = self.get_driver(device_id)
        if not driver:
            return

        # 执行前置Hook
        hook_manager.execute(HookPoint.BEFORE_DRIVER_QUIT, driver=driver)

        key = device_id or self._get_driver_key(driver)

        try:
            self.step_logger.step(f"关闭驱动: {key}")
            driver.quit()
            self.logger.info(f"驱动已关闭: {key}")
        except Exception as e:
            self.logger.warning(f"关闭驱动时出错: {e}")
        finally:
            if key in self._drivers:
                del self._drivers[key]
            if self._current_driver == driver:
                self._current_driver = None

            # 执行后置Hook
            hook_manager.execute(HookPoint.AFTER_DRIVER_QUIT, driver_key=key)

    def quit_all(self):
        """关闭所有驱动"""
        self.step_logger.step("关闭所有驱动")
        for key in list(self._drivers.keys()):
            self.quit_driver(key)
        self._drivers.clear()
        self._current_driver = None

    def _get_driver_key(self, driver: webdriver.Remote) -> Optional[str]:
        """根据驱动实例获取key"""
        for key, d in self._drivers.items():
            if d == driver:
                return key
        return None

    def restart_driver(self, device_id: Optional[str] = None) -> webdriver.Remote:
        """重启驱动"""
        driver = self.get_driver(device_id)
        platform = "android"  # 默认平台

        # 尝试获取原平台信息
        if driver:
            try:
                caps = driver.capabilities
                platform = caps.get('platformName', 'android').lower()
            except:
                pass

        self.quit_driver(device_id)
        time.sleep(2)
        return self.create_driver(platform)

    def is_driver_alive(self, device_id: Optional[str] = None) -> bool:
        """检查驱动是否存活"""
        driver = self.get_driver(device_id)
        if not driver:
            return False

        try:
            # 尝试执行简单命令检查驱动状态
            driver.current_window_handle
            return True
        except:
            return False

    def ensure_driver(self, platform: str = "android") -> webdriver.Remote:
        """
        确保驱动可用，如果不可用则重新创建

        Returns:
            webdriver.Remote: 可用的驱动实例
        """
        driver = self.get_driver()

        if driver and self.is_driver_alive():
            return driver

        self.logger.warning("驱动不可用，尝试重新创建")
        return self.create_driver(platform)

    def get_wait(self,
                 timeout: Optional[int] = None,
                 device_id: Optional[str] = None) -> WebDriverWait:
        """
        获取显式等待对象

        Args:
            timeout: 超时时间（秒）
            device_id: 设备标识

        Returns:
            WebDriverWait: 显式等待对象
        """
        driver = self.get_driver(device_id)
        if not driver:
            raise RuntimeError("驱动未初始化")

        timeout = timeout or self.config.test.explicit_wait
        poll_frequency = self.config.test.poll_frequency

        return WebDriverWait(driver, timeout, poll_frequency)

    def take_screenshot(self,
                        filename: Optional[str] = None,
                        device_id: Optional[str] = None) -> str:
        """
        截图

        Args:
            filename: 文件名
            device_id: 设备标识

        Returns:
            str: 截图文件路径
        """
        driver = self.get_driver(device_id)
        if not driver:
            raise RuntimeError("驱动未初始化")

        # 执行前置Hook
        hook_manager.execute(HookPoint.BEFORE_SCREENSHOT, driver=driver)

        if not filename:
            from datetime import datetime
            filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"

        filepath = f"reports/screenshots/{filename}"
        driver.get_screenshot_as_file(filepath)

        self.logger.info(f"截图保存: {filepath}")

        # 执行后置Hook
        hook_manager.execute(HookPoint.AFTER_SCREENSHOT,
                             filepath=filepath,
                             driver=driver)

        return filepath


# 便捷函数
def get_driver_manager() -> DriverManager:
    """获取驱动管理器实例"""
    return DriverManager()


def get_driver(device_id: Optional[str] = None) -> Optional[webdriver.Remote]:
    """获取驱动实例"""
    return DriverManager().get_driver(device_id)


def create_driver(platform: str = "android",
                  capabilities: Optional[Dict[str, Any]] = None,
                  device_id: Optional[str] = None) -> webdriver.Remote:
    """创建驱动"""
    return DriverManager().create_driver(platform, capabilities, device_id)
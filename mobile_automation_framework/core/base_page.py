"""
基础Page类
封装常用元素操作方法，支持链式调用，自动等待
"""
import time
from typing import Optional, List, Tuple, Union, Callable
from appium.webdriver import WebElement
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from mobile_automation_framework.drivers.driver_manager import get_driver_manager
from ..utils.logger import get_logger, StepLogger
from ..hooks.hook_manager import hook_manager, HookPoint
from mobile_automation_framework.drivers.driver_manager import get_driver_manager


class ElementLocator:
    """元素定位器"""
    
    def __init__(self, by: str, value: str, desc: str = ""):
        self.by = by
        self.value = value
        self.desc = desc or value
    
    def to_tuple(self) -> Tuple[str, str]:
        return (self.by, self.value)
    
    def __repr__(self):
        return f"ElementLocator({self.by}={self.value})"
    
    @classmethod
    def id(cls, value: str, desc: str = "") -> 'ElementLocator':
        return cls(AppiumBy.ID, value, desc)
    
    @classmethod
    def xpath(cls, value: str, desc: str = "") -> 'ElementLocator':
        return cls(AppiumBy.XPATH, value, desc)
    
    @classmethod
    def accessibility_id(cls, value: str, desc: str = "") -> 'ElementLocator':
        return cls(AppiumBy.ACCESSIBILITY_ID, value, desc)
    
    @classmethod
    def class_name(cls, value: str, desc: str = "") -> 'ElementLocator':
        return cls(AppiumBy.CLASS_NAME, value, desc)
    
    @classmethod
    def android_uiautomator(cls, value: str, desc: str = "") -> 'ElementLocator':
        return cls(AppiumBy.ANDROID_UIAUTOMATOR, value, desc)
    
    @classmethod
    def ios_predicate(cls, value: str, desc: str = "") -> 'ElementLocator':
        return cls(AppiumBy.IOS_PREDICATE, value, desc)
    
    @classmethod
    def ios_class_chain(cls, value: str, desc: str = "") -> 'ElementLocator':
        return cls(AppiumBy.IOS_CLASS_CHAIN, value, desc)
    
    @classmethod
    def name(cls, value: str, desc: str = "") -> 'ElementLocator':
        """通过name属性定位（通用）"""
        return cls(AppiumBy.NAME, value, desc)
    
    @classmethod
    def text(cls, value: str, desc: str = "") -> 'ElementLocator':
        """通过文本定位（Android）"""
        return cls(AppiumBy.ANDROID_UIAUTOMATOR, 
                  f'new UiSelector().text("{value}")',
                  desc or f"text={value}")
    
    @classmethod
    def text_contains(cls, value: str, desc: str = "") -> 'ElementLocator':
        """通过包含文本定位（Android）"""
        return cls(AppiumBy.ANDROID_UIAUTOMATOR,
                  f'new UiSelector().textContains("{value}")',
                  desc or f"textContains={value}")
    
    @classmethod
    def partial_text_ios(cls, value: str, desc: str = "") -> 'ElementLocator':
        """通过部分文本定位（iOS）"""
        return cls(AppiumBy.IOS_PREDICATE,
                  f'label CONTAINS "{value}"',
                  desc or f"label CONTAINS {value}")


class BasePage:
    """
    基础Page类
    所有Page类应继承此类
    """
    
    def __init__(self, driver=None):
        self.driver_manager = get_driver_manager()
        self.driver = driver or self.driver_manager.get_driver()
        self.logger = get_logger()
        self.step_logger = StepLogger(self.logger)
        self.config = self.driver_manager.config
        
        if not self.driver:
            raise RuntimeError("驱动未初始化，请先调用create_driver()")
    
    # ==================== 元素查找 ====================
    
    def find_element(self, 
                    locator: Union[ElementLocator, Tuple[str, str]],
                    timeout: Optional[int] = None,
                    must_exist: bool = True) -> Optional[WebElement]:
        """
        查找单个元素
        
        Args:
            locator: 元素定位器
            timeout: 超时时间
            must_exist: 是否必须存在
        
        Returns:
            WebElement: 找到的元素
        """
        if isinstance(locator, ElementLocator):
            by, value = locator.to_tuple()
            desc = locator.desc
        else:
            by, value = locator
            desc = value
        
        # 执行前置Hook
        hook_manager.execute(HookPoint.BEFORE_FIND_ELEMENT,
                           by=by, value=value, desc=desc)
        
        timeout = timeout or self.config.test.explicit_wait
        
        try:
            self.step_logger.debug(f"查找元素: {desc}")
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            
            # 执行后置Hook
            hook_manager.execute(HookPoint.AFTER_FIND_ELEMENT,
                               element=element, by=by, value=value)
            
            return element
            
        except TimeoutException:
            if must_exist:
                self.logger.error(f"元素未找到: {desc}")
                raise NoSuchElementException(f"元素未找到: {by}={value}")
            return None
    
    def find_elements(self, 
                     locator: Union[ElementLocator, Tuple[str, str]],
                     timeout: Optional[int] = None) -> List[WebElement]:
        """
        查找多个元素
        
        Args:
            locator: 元素定位器
            timeout: 超时时间
        
        Returns:
            List[WebElement]: 元素列表
        """
        if isinstance(locator, ElementLocator):
            by, value = locator.to_tuple()
            desc = locator.desc
        else:
            by, value = locator
            desc = value
        
        timeout = timeout or self.config.test.explicit_wait
        
        try:
            self.step_logger.debug(f"查找元素列表: {desc}")
            return WebDriverWait(self.driver, timeout).until(
                EC.presence_of_all_elements_located((by, value))
            )
        except TimeoutException:
            return []
    
    def wait_for_element(self, 
                        locator: Union[ElementLocator, Tuple[str, str]],
                        timeout: Optional[int] = None) -> WebElement:
        """等待元素出现"""
        return self.find_element(locator, timeout, must_exist=True)
    
    def wait_for_element_visible(self,
                                locator: Union[ElementLocator, Tuple[str, str]],
                                timeout: Optional[int] = None) -> WebElement:
        """等待元素可见"""
        if isinstance(locator, ElementLocator):
            by, value = locator.to_tuple()
        else:
            by, value = locator
        
        timeout = timeout or self.config.test.explicit_wait
        
        return WebDriverWait(self.driver, timeout).until(
            EC.visibility_of_element_located((by, value))
        )
    
    def wait_for_element_clickable(self,
                                  locator: Union[ElementLocator, Tuple[str, str]],
                                  timeout: Optional[int] = None) -> WebElement:
        """等待元素可点击"""
        if isinstance(locator, ElementLocator):
            by, value = locator.to_tuple()
        else:
            by, value = locator
        
        timeout = timeout or self.config.test.explicit_wait
        
        return WebDriverWait(self.driver, timeout).until(
            EC.element_to_be_clickable((by, value))
        )
    
    def is_element_exist(self, 
                        locator: Union[ElementLocator, Tuple[str, str]],
                        timeout: int = 3) -> bool:
        """检查元素是否存在"""
        try:
            self.find_element(locator, timeout, must_exist=False)
            return True
        except:
            return False
    
    # ==================== 元素操作 ====================
    
    def click(self, 
             locator: Union[ElementLocator, Tuple[str, str], WebElement],
             timeout: Optional[int] = None) -> 'BasePage':
        """
        点击元素
        
        Returns:
            BasePage: 支持链式调用
        """
        if isinstance(locator, WebElement):
            element = locator
            desc = "WebElement"
        else:
            element = self.wait_for_element_clickable(locator, timeout)
            desc = locator.desc if isinstance(locator, ElementLocator) else str(locator)
        
        # 执行前置Hook
        hook_manager.execute(HookPoint.BEFORE_CLICK, element=element)
        
        self.step_logger.step(f"点击元素: {desc}")
        element.click()
        
        # 执行后置Hook
        hook_manager.execute(HookPoint.AFTER_CLICK, element=element)
        
        return self
    
    def send_keys(self,
                 locator: Union[ElementLocator, Tuple[str, str], WebElement],
                 text: str,
                 clear_first: bool = True,
                 timeout: Optional[int] = None) -> 'BasePage':
        """
        输入文本
        
        Returns:
            BasePage: 支持链式调用
        """
        if isinstance(locator, WebElement):
            element = locator
            desc = "WebElement"
        else:
            element = self.wait_for_element(locator, timeout)
            desc = locator.desc if isinstance(locator, ElementLocator) else str(locator)
        
        # 执行前置Hook
        hook_manager.execute(HookPoint.BEFORE_SEND_KEYS, 
                           element=element, text=text)
        
        self.step_logger.step(f"输入文本到: {desc}")
        
        if clear_first:
            element.clear()
        
        element.send_keys(text)
        
        # 执行后置Hook
        hook_manager.execute(HookPoint.AFTER_SEND_KEYS,
                           element=element, text=text)
        
        return self
    
    def get_text(self,
                locator: Union[ElementLocator, Tuple[str, str], WebElement],
                timeout: Optional[int] = None) -> str:
        """获取元素文本"""
        if isinstance(locator, WebElement):
            element = locator
        else:
            element = self.find_element(locator, timeout)
        
        return element.text
    
    def get_attribute(self,
                     locator: Union[ElementLocator, Tuple[str, str], WebElement],
                     attribute: str,
                     timeout: Optional[int] = None) -> str:
        """获取元素属性"""
        if isinstance(locator, WebElement):
            element = locator
        else:
            element = self.find_element(locator, timeout)
        
        return element.get_attribute(attribute)
    
    def clear(self,
             locator: Union[ElementLocator, Tuple[str, str], WebElement],
             timeout: Optional[int] = None) -> 'BasePage':
        """清空输入框"""
        if isinstance(locator, WebElement):
            element = locator
        else:
            element = self.find_element(locator, timeout)
        
        element.clear()
        return self
    
    # ==================== 手势操作 ====================
    
    def swipe(self, 
             start_x: int, start_y: int,
             end_x: int, end_y: int,
             duration: int = 800) -> 'BasePage':
        """
        滑动操作
        
        Args:
            start_x: 起始X坐标
            start_y: 起始Y坐标
            end_x: 结束X坐标
            end_y: 结束Y坐标
            duration: 持续时间（毫秒）
        """
        self.step_logger.step(f"滑动: ({start_x},{start_y}) -> ({end_x},{end_y})")
        self.driver.swipe(start_x, start_y, end_x, end_y, duration)
        return self
    
    def swipe_up(self, duration: int = 800) -> 'BasePage':
        """向上滑动"""
        size = self.driver.get_window_size()
        x = size['width'] // 2
        start_y = int(size['height'] * 0.8)
        end_y = int(size['height'] * 0.2)
        return self.swipe(x, start_y, x, end_y, duration)
    
    def swipe_down(self, duration: int = 800) -> 'BasePage':
        """向下滑动"""
        size = self.driver.get_window_size()
        x = size['width'] // 2
        start_y = int(size['height'] * 0.2)
        end_y = int(size['height'] * 0.8)
        return self.swipe(x, start_y, x, end_y, duration)
    
    def swipe_left(self, duration: int = 800) -> 'BasePage':
        """向左滑动"""
        size = self.driver.get_window_size()
        y = size['height'] // 2
        start_x = int(size['width'] * 0.8)
        end_x = int(size['width'] * 0.2)
        return self.swipe(start_x, y, end_x, y, duration)
    
    def swipe_right(self, duration: int = 800) -> 'BasePage':
        """向右滑动"""
        size = self.driver.get_window_size()
        y = size['height'] // 2
        start_x = int(size['width'] * 0.2)
        end_x = int(size['width'] * 0.8)
        return self.swipe(start_x, y, end_x, y, duration)
    
    def tap(self, x: int, y: int) -> 'BasePage':
        """点击坐标"""
        self.step_logger.step(f"点击坐标: ({x}, {y})")
        self.driver.tap([(x, y)])
        return self
    
    def long_press(self, 
                  locator: Union[ElementLocator, Tuple[str, str], WebElement],
                  duration: int = 1000,
                  timeout: Optional[int] = None) -> 'BasePage':
        """长按元素"""
        if isinstance(locator, WebElement):
            element = locator
        else:
            element = self.find_element(locator, timeout)
        
        from appium.webdriver.common.touch_action import TouchAction
        action = TouchAction(self.driver)
        action.long_press(element, duration=duration).release().perform()
        return self
    
    # ==================== 等待方法 ====================
    
    def sleep(self, seconds: float) -> 'BasePage':
        """强制等待"""
        time.sleep(seconds)
        return self
    
    def wait_for(self, 
                condition: Callable,
                timeout: Optional[int] = None,
                message: str = ""):
        """自定义条件等待"""
        timeout = timeout or self.config.test.explicit_wait
        return WebDriverWait(self.driver, timeout).until(condition, message)
    
    def wait_until(self,
                  locator: Union[ElementLocator, Tuple[str, str]],
                  condition_func,
                  timeout: Optional[int] = None):
        """等待元素满足特定条件"""
        if isinstance(locator, ElementLocator):
            by, value = locator.to_tuple()
        else:
            by, value = locator
        
        timeout = timeout or self.config.test.explicit_wait
        
        def condition(driver):
            try:
                element = driver.find_element(by, value)
                return condition_func(element)
            except:
                return False
        
        return WebDriverWait(self.driver, timeout).until(condition)
    
    # ==================== 系统操作 ====================
    
    def take_screenshot(self, filename: Optional[str] = None) -> str:
        """截图"""
        return self.driver_manager.take_screenshot(filename)
    
    def get_page_source(self) -> str:
        """获取页面源码"""
        return self.driver.page_source
    
    def back(self) -> 'BasePage':
        """返回"""
        self.driver.back()
        return self
    
    def quit(self):
        """退出驱动"""
        self.driver_manager.quit_driver()
    
    def launch_app(self) -> 'BasePage':
        """启动应用"""
        self.driver.launch_app()
        return self
    
    def close_app(self) -> 'BasePage':
        """关闭应用"""
        self.driver.close_app()
        return self
    
    def reset_app(self) -> 'BasePage':
        """重置应用"""
        self.driver.reset()
        return self
    
    def install_app(self, app_path: str) -> 'BasePage':
        """安装应用"""
        self.driver.install_app(app_path)
        return self
    
    def remove_app(self, app_id: str) -> 'BasePage':
        """卸载应用"""
        self.driver.remove_app(app_id)
        return self
    
    def hide_keyboard(self) -> 'BasePage':
        """隐藏键盘"""
        try:
            self.driver.hide_keyboard()
        except:
            pass
        return self
    
    def set_implicit_wait(self, seconds: int) -> 'BasePage':
        """设置隐式等待"""
        self.driver.implicitly_wait(seconds)
        return self
    def is_element_present(self, locator, timeout=3):
        """检查元素是否存在"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(locator)
            )
            return True
        except:
            return False


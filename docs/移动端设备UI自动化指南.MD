# 移动端UI自动化测试框架

> 支持Android和iOS双平台的自动化测试框架，具备动态配置、完善的日志系统、美观的测试报告和灵活的Hook扩展机制。

---

## 目录

1. [项目结构](#项目结构)
2. [功能特性](#功能特性)
3. [环境准备](#环境准备)
4. [配置说明](#配置说明)
5. [快速开始](#快速开始)
6. [核心模块详解](#核心模块详解)
7. [Hook系统](#hook系统)
8. [执行引擎](#执行引擎)
9. [使用示例](#使用示例)
10. [API参考](#api参考)

---

## 项目结构

```
mobile_automation_framework/
├── config/                     # 配置管理
│   ├── __init__.py
│   └── settings.py             # 动态配置系统
├── core/                       # 核心模块
│   ├── __init__.py
│   ├── base_page.py            # 基础Page类、元素定位
│   └── test_runner.py          # 执行引擎
├── drivers/                    # 驱动管理
│   ├── __init__.py
│   └── driver_manager.py       # Android/iOS驱动管理
├── hooks/                      # Hook系统
│   ├── __init__.py
│   └── hook_manager.py         # 插件扩展机制
├── pages/                      # 页面对象
│   ├── __init__.py
│   ├── login_page.py           # 登录页示例
│   └── home_page.py            # 首页示例
├── tests/                      # 测试用例
│   ├── __init__.py
│   ├── test_login.py           # 登录测试示例
│   └── test_home.py            # 首页测试示例
├── utils/                      # 工具模块
│   ├── __init__.py
│   ├── logger.py               # 日志系统
│   └── reporter.py             # 测试报告系统
└── __init__.py
```

---

## 功能特性

| 特性 | 描述 |
|------|------|
| **跨平台支持** | 同时支持Android和iOS平台 |
| **动态配置** | YAML/JSON配置文件，支持环境变量覆盖 |
| **日志系统** | 彩色控制台输出，文件日志自动轮转 |
| **测试报告** | 美观的HTML报告，支持截图嵌入 |
| **Hook系统** | 20+挂载点，支持自定义扩展 |
| **执行引擎** | 顺序/并发执行，失败重试机制 |
| **Page模式** | 链式调用，智能等待封装 |

---

## 环境准备

### 安装依赖

```bash
pip install -r requirements.txt
```

### 核心依赖

- `Appium-Python-Client>=2.11.0` - Appium Python客户端
- `selenium>=4.15.0` - WebDriver支持
- `colorlog>=6.7.0` - 彩色日志输出
- `PyYAML>=6.0.1` - YAML配置解析
- `pytest>=7.4.0` - 测试框架

### 环境要求

- Python 3.8+
- Appium Server 2.0+
- Android SDK / Xcode (对应平台)

---

## 配置说明

### 配置文件 (config.yaml)

```yaml
# Appium服务器配置
appium:
  host: "127.0.0.1"
  port: 4723
  path: "/wd/hub"

# Android设备配置
android:
  platform_name: "Android"
  automation_name: "UiAutomator2"
  device_name: "Android Device"
  udid: ""                    # 设备ID，空则自动选择
  app_package: "com.example.app"
  app_activity: ".MainActivity"
  app: ""                    # APK路径
  no_reset: false
  full_reset: false
  new_command_timeout: 300
  auto_grant_permissions: true

# iOS设备配置
ios:
  platform_name: "iOS"
  automation_name: "XCUITest"
  device_name: "iPhone"
  udid: ""                   # 设备UDID
  bundle_id: "com.example.app"
  app: ""                   # IPA路径
  auto_accept_alerts: true

# 日志配置
log:
  level: "INFO"             # DEBUG, INFO, WARNING, ERROR
  log_dir: "logs"
  max_bytes: 10485760       # 10MB
  backup_count: 5

# 测试报告配置
report:
  output_dir: "reports"
  title: "移动端自动化测试报告"
  screenshot_on_failure: true

# 测试执行配置
test:
  implicit_wait: 10         # 隐式等待（秒）
  explicit_wait: 30         # 显式等待（秒）
  retry_count: 1            # 失败重试次数
  parallel: false           # 是否并行执行
  max_workers: 2            # 最大并发数
```

### 环境变量覆盖

支持通过环境变量覆盖配置：

```bash
export APPIUM_HOST="192.168.1.100"
export APPIUM_PORT="4723"
export ANDROID_DEVICE="Pixel 4"
export LOG_LEVEL="DEBUG"
```

---

## 快速开始

### 1. 创建Page类

```python
from mobile_automation_framework.core.base_page import BasePage, ElementLocator

class LoginPage(BasePage):
    # 定义元素定位器
    USERNAME_INPUT = ElementLocator.id("com.example.app:id/et_username")
    PASSWORD_INPUT = ElementLocator.id("com.example.app:id/et_password")
    LOGIN_BUTTON = ElementLocator.id("com.example.app:id/btn_login")
    
    def login(self, username: str, password: str):
        """登录操作"""
        return (self
                .send_keys(self.USERNAME_INPUT, username)
                .send_keys(self.PASSWORD_INPUT, password)
                .click(self.LOGIN_BUTTON))
```

### 2. 编写测试用例

```python
import pytest
from mobile_automation_framework.drivers.driver_manager import create_driver, get_driver_manager
from mobile_automation_framework.pages.login_page import LoginPage

class TestLogin:
    @pytest.fixture(scope="class")
    def driver(self):
        driver = create_driver(platform="android")
        yield driver
        get_driver_manager().quit_all()
    
    @pytest.fixture
    def login_page(self, driver):
        return LoginPage(driver)
    
    def test_login_success(self, login_page):
        """测试正常登录"""
        login_page.login("testuser", "password123")
```

### 3. 执行测试

```bash
# 使用配置文件执行
python run_tests.py -c config.yaml

# 使用pytest执行
python run_tests.py --pytest

# 指定平台
python run_tests.py -p ios
```

---

## 核心模块详解

### 配置管理 (config/settings.py)

```python
from mobile_automation_framework.config import get_config

# 加载配置
config = get_config("config.yaml")

# 访问配置
print(config.appium.server_url)
print(config.android.app_package)

# 动态修改配置
config.update("android", "app_package", "com.new.app")

# 保存配置
config.save("new_config.yaml")
```

### 日志系统 (utils/logger.py)

```python
from mobile_automation_framework.utils.logger import get_logger, StepLogger

# 获取日志记录器
logger = get_logger()
logger.info("这是一条信息日志")
logger.error("这是一条错误日志")

# 步骤日志
step_logger = StepLogger()
step_logger.step("执行登录操作")
step_logger.sub_step("输入用户名")
```

### 驱动管理 (drivers/driver_manager.py)

```python
from mobile_automation_framework.drivers import create_driver, get_driver_manager

# 创建驱动
driver = create_driver(platform="android")

# 获取驱动管理器
driver_mgr = get_driver_manager()

# 截图
driver_mgr.take_screenshot("screenshot.png")

# 关闭驱动
driver_mgr.quit_all()
```

### 基础Page类 (core/base_page.py)

```python
from mobile_automation_framework.core import BasePage, ElementLocator

class MyPage(BasePage):
    BUTTON = ElementLocator.id("btn_id")
    
    def click_button(self):
        # 链式调用
        return self.click(self.BUTTON).sleep(1)
    
    def swipe_page(self):
        # 手势操作
        return self.swipe_up().swipe_down()
```

### 元素定位器

```python
from mobile_automation_framework.core.base_page import ElementLocator

# Android定位
ElementLocator.id("com.app:id/btn")                    # ID定位
ElementLocator.xpath("//Button[@text='登录']")          # XPath定位
ElementLocator.text("登录")                             # 文本定位
ElementLocator.text_contains("登录")                    # 包含文本
ElementLocator.android_uiautomator('new UiSelector().resourceId("id")')

# iOS定位
ElementLocator.ios_predicate('label == "登录"')         # Predicate定位
ElementLocator.ios_class_chain('**/Button[`label == "登录"`]')
ElementLocator.accessibility_id("login_btn")           # Accessibility ID
```

---

## Hook系统

### 内置Hook挂载点

| Hook点 | 触发时机 |
|--------|----------|
| `BEFORE_DRIVER_INIT` | 驱动初始化前 |
| `AFTER_DRIVER_INIT` | 驱动初始化后 |
| `BEFORE_TEST` | 测试开始前 |
| `AFTER_TEST` | 测试结束后 |
| `BEFORE_CASE` | 用例执行前 |
| `AFTER_CASE` | 用例执行后 |
| `CASE_SUCCESS` | 用例成功时 |
| `CASE_FAILURE` | 用例失败时 |
| `BEFORE_STEP` | 步骤执行前 |
| `AFTER_STEP` | 步骤执行后 |
| `BEFORE_SCREENSHOT` | 截图前 |
| `AFTER_SCREENSHOT` | 截图后 |

### 使用Hook

```python
from mobile_automation_framework.hooks import hook_manager, HookPoint, before_case, on_failure

# 方式1: 使用装饰器
@before_case()
def log_case_start(context):
    case_name = context.get('case_name')
    print(f"开始执行: {case_name}")

@on_failure()
def take_screenshot_on_fail(context):
    driver = context.get('driver')
    if driver:
        driver.get_screenshot_as_file("fail.png")

# 方式2: 直接注册
@hook_manager.register(HookPoint.BEFORE_STEP)
def log_step(context):
    print(f"执行步骤: {context.data}")
```

### 内置Hooks

```python
from mobile_automation_framework.hooks import BuiltinHooks

# 注册所有内置Hook
BuiltinHooks.register_all()
```

---

## 执行引擎

### 基本使用

```python
from mobile_automation_framework.core import TestRunner

# 创建执行器
runner = TestRunner(
    report_dir="reports",
    report_title="测试报告",
    max_workers=1,      # 并发数
    retry_count=1       # 重试次数
)

# 定义测试用例
def test_case_1():
    assert True

def test_case_2():
    assert True

# 执行测试
results = runner.run(
    test_cases=[test_case_1, test_case_2],
    suite_name="回归测试套件"
)
```

### 测试套件构建器

```python
from mobile_automation_framework.core import TestSuiteBuilder

builder = TestSuiteBuilder()

# 添加测试用例
builder.add_test(test_case_1).add_test(test_case_2)

# 设置前置/后置
def setup():
    print("套件前置")

def teardown():
    print("套件后置")

builder.setup(setup).teardown(teardown)

# 构建并执行
test_cases = builder.build()
runner.run(test_cases)
```

### 装饰器

```python
from mobile_automation_framework.core import testcase, skip

@testcase(tags=["login", "smoke"])
def test_login():
    """带标签的测试用例"""
    pass

@skip(reason="功能未实现")
def test_new_feature():
    """跳过的测试用例"""
    pass
```

---

## 使用示例

### 完整测试流程

```python
import pytest
from mobile_automation_framework.drivers import create_driver, get_driver_manager
from mobile_automation_framework.pages.login_page import LoginPage
from mobile_automation_framework.pages.home_page import HomePage

class TestWorkflow:
    @pytest.fixture(scope="class")
    def driver(self):
        """测试前置：创建驱动"""
        driver = create_driver(platform="android")
        yield driver
        get_driver_manager().quit_all()
    
    def test_login_and_navigate(self, driver):
        """测试登录并导航"""
        # 登录
        login_page = LoginPage(driver)
        login_page.login("user", "pass")
        
        # 首页操作
        home_page = HomePage(driver)
        home_page.search("关键词")
        home_page.switch_to_tab("profile")
```

### 多设备测试

```python
from mobile_automation_framework.drivers import get_driver_manager

# 创建多个驱动
driver_mgr = get_driver_manager()
android_driver = driver_mgr.create_driver(platform="android", device_id="device1")
ios_driver = driver_mgr.create_driver(platform="ios", device_id="device2")

# 切换驱动
driver_mgr.switch_driver("device1")

# 关闭指定驱动
driver_mgr.quit_driver("device1")
```

### 自定义Hook示例

```python
from mobile_automation_framework.hooks import hook_manager, HookPoint

# 性能监控Hook
@hook_manager.register(HookPoint.BEFORE_CASE)
def start_timer(context):
    import time
    context.set('start_time', time.time())

@hook_manager.register(HookPoint.AFTER_CASE)
def print_duration(context):
    import time
    start = context.get('start_time')
    duration = time.time() - start
    print(f"用例执行耗时: {duration:.2f}s")
```

---

## API参考

### BasePage 方法

| 方法 | 说明 |
|------|------|
| `find_element(locator)` | 查找元素 |
| `click(locator)` | 点击元素 |
| `send_keys(locator, text)` | 输入文本 |
| `get_text(locator)` | 获取文本 |
| `swipe_up/down/left/right()` | 滑动操作 |
| `sleep(seconds)` | 强制等待 |
| `take_screenshot()` | 截图 |
| `back()` | 返回 |

### DriverManager 方法

| 方法 | 说明 |
|------|------|
| `create_driver(platform)` | 创建驱动 |
| `get_driver(device_id)` | 获取驱动 |
| `switch_driver(device_id)` | 切换驱动 |
| `quit_driver(device_id)` | 关闭驱动 |
| `quit_all()` | 关闭所有驱动 |
| `take_screenshot(filename)` | 截图 |

### ConfigManager 方法

| 方法 | 说明 |
|------|------|
| `load_config(file)` | 加载配置文件 |
| `get(key, default)` | 获取配置项 |
| `set(key, value)` | 设置配置项 |
| `update(section, key, value)` | 更新配置 |
| `save(file)` | 保存配置 |

---

## 注意事项

1. **设备连接**：确保设备已连接并通过`adb devices`或`xcrun simctl list`可见
2. **Appium服务**：测试前启动Appium服务器
3. **元素定位**：建议使用Accessibility ID，提高跨平台兼容性
4. **等待策略**：合理使用显式等待，避免使用固定sleep
5. **异常处理**：Page类方法返回self支持链式调用，注意异常中断

---

## 扩展开发

### 自定义Reporter

```python
from mobile_automation_framework.utils.reporter import ReportManager

class CustomReporter(ReportManager):
    def generate_custom_report(self):
        # 自定义报告逻辑
        pass
```

### 自定义Hook

```python
from mobile_automation_framework.hooks import HookPoint, hook_manager

# 定义新的Hook挂载点（需修改源码）
# 或复用现有挂载点

@hook_manager.register(HookPoint.BEFORE_STEP)
def custom_step_hook(context):
    # 自定义步骤处理
    pass
```

---

## 更新日志

### v1.0.0
- 初始版本发布
- 支持Android/iOS双平台
- 动态配置系统
- 完善的日志和报告
- Hook扩展机制

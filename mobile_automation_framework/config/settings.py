"""
动态配置管理系统
支持YAML/JSON配置文件，环境变量覆盖，运行时动态修改
"""
import os
import yaml
import json
from pathlib import Path
from typing import Any, Dict, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class AppiumConfig:
    """Appium服务器配置"""
    host: str = "127.0.0.1"
    port: int = 4723
    path: str = ""
   # path: str = "/wd/hub"
    
    @property
    def server_url(self) -> str:
        return f"http://{self.host}:{self.port}{self.path}"


@dataclass
class AndroidCapabilities:
    """Android设备Capability配置"""
    platform_name: str = "Android"
    automation_name: str = "UiAutomator2"
    device_name: str = ""
    udid: str = ""
    app_package: str = ""
    app_activity: str = ""
    app: str = ""
    no_reset: bool = False
    full_reset: bool = False
    new_command_timeout: int = 300
    auto_grant_permissions: bool = True
    unicode_keyboard: bool = True
    reset_keyboard: bool = True
    skip_device_initialization: bool = True
    ensure_webviews_have_pages: bool = True
    native_web_screenshot: bool = True
    connect_hardware_keyboard: bool = True

    def to_dict(self) -> Dict[str, Any]:
        caps = {
            "platformName": self.platform_name,
            "automationName": self.automation_name,
            "newCommandTimeout": self.new_command_timeout,
            "noReset": self.no_reset,
            "fullReset": self.full_reset,
            "autoGrantPermissions": self.auto_grant_permissions,
            "unicodeKeyboard": self.unicode_keyboard,
            "resetKeyboard": self.reset_keyboard,
            "skipDeviceInitialization": self.skip_device_initialization,
            "ensureWebviewsHavePages": self.ensure_webviews_have_pages,
            "nativeWebScreenshot": self.native_web_screenshot,
            "connectHardwareKeyboard": self.connect_hardware_keyboard,
        }
        if self.device_name:
            caps["deviceName"] = self.device_name
        if self.udid:
            caps["udid"] = self.udid
        if self.app_package:
            caps["appPackage"] = self.app_package
        if self.app_activity:
            caps["appActivity"] = self.app_activity
        if self.app:
            caps["app"] = self.app
        return caps


@dataclass
class IOSCapabilities:
    """iOS设备Capability配置"""
    platform_name: str = "iOS"
    automation_name: str = "XCUITest"
    device_name: str = ""
    udid: str = ""
    bundle_id: str = ""
    app: str = ""
    no_reset: bool = False
    full_reset: bool = False
    new_command_timeout: int = 300
    auto_accept_alerts: bool = True
    wda_local_port: int = 8100
    
    def to_dict(self) -> Dict[str, Any]:
        caps = {
            "platformName": self.platform_name,
            "automationName": self.automation_name,
            "newCommandTimeout": self.new_command_timeout,
            "noReset": self.no_reset,
            "fullReset": self.full_reset,
            "autoAcceptAlerts": self.auto_accept_alerts,
        }
        if self.device_name:
            caps["deviceName"] = self.device_name
        if self.udid:
            caps["udid"] = self.udid
        if self.bundle_id:
            caps["bundleId"] = self.bundle_id
        if self.app:
            caps["app"] = self.app
        if self.wda_local_port:
            caps["wdaLocalPort"] = self.wda_local_port
        return caps


@dataclass
class LogConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_enabled: bool = True
    console_enabled: bool = True
    log_dir: str = "logs"
    max_bytes: int = 10485760  # 10MB
    backup_count: int = 5


@dataclass
class ReportConfig:
    """测试报告配置"""
    output_dir: str = "reports"
    title: str = "移动端自动化测试报告"
    description: str = ""
    theme: str = "theme_default"  # theme_default, theme_simple
    language: str = "zh-CN"
    screenshot_on_failure: bool = True
    video_recording: bool = False


@dataclass
class TestConfig:
    """测试执行配置"""
    implicit_wait: int = 10
    explicit_wait: int = 30
    poll_frequency: float = 0.5
    retry_count: int = 1
    parallel: bool = False
    max_workers: int = 2


class ConfigManager:
    """
    配置管理器 - 单例模式
    支持动态加载、环境变量覆盖、运行时修改
    """
    _instance: Optional['ConfigManager'] = None
    _config_file: Optional[Path] = None
    
    def __new__(cls, config_file: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config_file: Optional[str] = None):
        if self._initialized:
            return
        
        self.appium = AppiumConfig()
        self.android = AndroidCapabilities()
        self.ios = IOSCapabilities()
        self.log = LogConfig()
        self.report = ReportConfig()
        self.test = TestConfig()
        
        # 自定义配置存储
        self._custom_config: Dict[str, Any] = {}
        
        # 加载配置文件
        if config_file:
            self.load_config(config_file)
        else:
            # 尝试加载默认配置文件
            self._load_default_config()
        
        # 环境变量覆盖
        self._override_from_env()
        
        self._initialized = True
    
    def _load_default_config(self):
        """加载默认配置文件"""
        default_paths = [
            Path("config.yaml"),
            Path("config.json"),
            Path("config/config.yaml"),
            Path("config/config.json"),
        ]
        
        for path in default_paths:
            if path.exists():
                self.load_config(str(path))
                break
    
    def load_config(self, config_file: str):
        """加载配置文件"""
        path = Path(config_file)
        if not path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_file}")
        
        self._config_file = path
        
        with open(path, 'r', encoding='utf-8') as f:
            if path.suffix in ['.yaml', '.yml']:
                data = yaml.safe_load(f)
            elif path.suffix == '.json':
                data = json.load(f)
            else:
                raise ValueError(f"不支持的配置文件格式: {path.suffix}")
        
        self._apply_config(data)
    
    def _apply_config(self, data: Dict[str, Any]):
        """应用配置数据"""
        if 'appium' in data:
            self._update_dataclass(self.appium, data['appium'])
        if 'android' in data:
            self._update_dataclass(self.android, data['android'])
        if 'ios' in data:
            self._update_dataclass(self.ios, data['ios'])
        if 'log' in data:
            self._update_dataclass(self.log, data['log'])
        if 'report' in data:
            self._update_dataclass(self.report, data['report'])
        if 'test' in data:
            self._update_dataclass(self.test, data['test'])
        
        # 存储自定义配置
        for key, value in data.items():
            if key not in ['appium', 'android', 'ios', 'log', 'report', 'test']:
                self._custom_config[key] = value
    
    def _update_dataclass(self, obj: Any, data: Dict[str, Any]):
        """更新数据类实例"""
        for key, value in data.items():
            if hasattr(obj, key):
                setattr(obj, key, value)
    
    def _override_from_env(self):
        """从环境变量覆盖配置"""
        env_mappings = {
            'APPIUM_HOST': ('appium', 'host'),
            'APPIUM_PORT': ('appium', 'port'),
            'ANDROID_DEVICE': ('android', 'device_name'),
            'ANDROID_UDID': ('android', 'udid'),
            'IOS_DEVICE': ('ios', 'device_name'),
            'IOS_UDID': ('ios', 'udid'),
            'LOG_LEVEL': ('log', 'level'),
            'REPORT_DIR': ('report', 'output_dir'),
        }
        
        for env_var, (section, key) in env_mappings.items():
            value = os.getenv(env_var)
            if value:
                obj = getattr(self, section)
                # 类型转换
                current_val = getattr(obj, key)
                if isinstance(current_val, bool):
                    value = value.lower() in ('true', '1', 'yes')
                elif isinstance(current_val, int):
                    value = int(value)
                setattr(obj, key, value)
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取自定义配置项"""
        return self._custom_config.get(key, default)
    
    def set(self, key: str, value: Any):
        """设置自定义配置项"""
        self._custom_config[key] = value
    
    def update(self, section: str, key: str, value: Any):
        """动态更新配置"""
        if hasattr(self, section):
            obj = getattr(self, section)
            if hasattr(obj, key):
                setattr(obj, key, value)
    
    def save(self, config_file: Optional[str] = None):
        """保存配置到文件"""
        path = Path(config_file) if config_file else self._config_file
        if not path:
            raise ValueError("未指定配置文件路径")
        
        data = {
            'appium': asdict(self.appium),
            'android': asdict(self.android),
            'ios': asdict(self.ios),
            'log': asdict(self.log),
            'report': asdict(self.report),
            'test': asdict(self.test),
            **self._custom_config
        }
        
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            if path.suffix in ['.yaml', '.yml']:
                yaml.dump(data, f, allow_unicode=True, default_flow_style=False)
            elif path.suffix == '.json':
                json.dump(data, f, indent=2, ensure_ascii=False)
    
    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            'appium': asdict(self.appium),
            'android': asdict(self.android),
            'ios': asdict(self.ios),
            'log': asdict(self.log),
            'report': asdict(self.report),
            'test': asdict(self.test),
            **self._custom_config
        }


# 全局配置实例
def get_config(config_file: Optional[str] = None) -> ConfigManager:
    """获取配置管理器实例"""
    return ConfigManager(config_file)


def reset_config():
    """重置配置（用于测试）"""
    ConfigManager._instance = None

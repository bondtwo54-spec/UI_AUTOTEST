"""
TOML配置文件模块
提供TOML格式配置文件的读取和管理功能
"""
import os
import toml
from pathlib import Path
from typing import Dict, Any, Optional


class TomlConfig:
    """TOML配置管理器"""
    
    _instance = None
    _config_data = {}
    
    def __new__(cls, config_file: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config_file: Optional[str] = None):
        if self._initialized:
            return
        
        self.config_file = config_file or self._get_default_config_file()
        self._load_config()
        self._initialized = True
    
    def _get_default_config_file(self) -> str:
        """获取默认配置文件路径"""
        current_dir = Path(__file__).parent
        return str(current_dir / "conf.toml")
    
    def _load_config(self):
        """加载TOML配置文件"""
        if os.path.exists(self.config_file):
            try:
                self._config_data = toml.load(self.config_file)
            except Exception as e:
                print(f"加载TOML配置文件失败: {e}")
                self._config_data = {}
        else:
            print(f"TOML配置文件不存在: {self.config_file}")
            self._config_data = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项，支持点号分隔的嵌套键
        例如: get("android.device_name")
        """
        keys = key.split('.')
        value = self._config_data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """获取整个配置节"""
        return self._config_data.get(section, {})
    
    def reload(self):
        """重新加载配置"""
        self._load_config()
    
    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return self._config_data.copy()


def get_toml_config(config_file: Optional[str] = None) -> TomlConfig:
    """获取TOML配置实例"""
    return TomlConfig(config_file)


# 便捷函数
def get_config_value(key: str, default: Any = None) -> Any:
    """获取配置值"""
    return get_toml_config().get(key, default)


def get_android_config() -> Dict[str, Any]:
    """获取Android配置"""
    return get_toml_config().get_section("android")


def get_ios_config() -> Dict[str, Any]:
    """获取iOS配置"""
    return get_toml_config().get_section("ios")


def get_appium_config() -> Dict[str, Any]:
    """获取Appium配置"""
    return get_toml_config().get_section("appium")


def get_test_config() -> Dict[str, Any]:
    """获取测试配置"""
    return get_toml_config().get_section("test")


def get_devices_config() -> list:
    """获取多设备配置"""
    return get_toml_config().get("devices", [])

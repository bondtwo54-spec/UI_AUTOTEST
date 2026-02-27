"""
环境变量配置模块
提供环境变量的加载和管理功能
支持 .env 文件和环境变量覆盖
"""
import os
from pathlib import Path
from typing import Dict, Any, Optional


class EnvConfig:
    """环境变量配置管理器"""
    
    _instance = None
    _env_data = {}
    _loaded = False
    
    def __new__(cls, env_file: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, env_file: Optional[str] = None):
        if self._initialized:
            return
        
        self.env_file = env_file or self._get_default_env_file()
        self._load_env()
        self._initialized = True
    
    def _get_default_env_file(self) -> str:
        """获取默认环境文件路径"""
        current_dir = Path(__file__).parent
        # 根据当前环境选择文件
        env = os.getenv("ENV", "dev")
        return str(current_dir / f"{env}.env")
    
    def _load_env(self):
        """加载环境变量文件"""
        # 首先加载 .env 文件
        if os.path.exists(self.env_file):
            try:
                with open(self.env_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        # 跳过空行和注释
                        if not line or line.startswith('#'):
                            continue
                        # 解析键值对
                        if '=' in line:
                            key, value = line.split('=', 1)
                            key = key.strip()
                            value = value.strip().strip('"\'')  # 去除引号
                            self._env_data[key] = value
                            # 同时设置到系统环境变量
                            os.environ[key] = value
            except Exception as e:
                print(f"加载环境变量文件失败: {e}")
        
        # 从系统环境变量中读取（覆盖文件中的值）
        for key in self._env_data:
            env_value = os.getenv(key)
            if env_value is not None:
                self._env_data[key] = env_value
        
        self._loaded = True
    
    def get(self, key: str, default: Any = None, var_type: type = str) -> Any:
        """
        获取环境变量值
        
        Args:
            key: 环境变量名
            default: 默认值
            var_type: 变量类型 (str, int, bool)
        """
        value = self._env_data.get(key) or os.getenv(key, default)
        
        if value is None:
            return default
        
        # 类型转换
        if var_type == bool:
            if isinstance(value, str):
                return value.lower() in ('true', '1', 'yes', 'on')
            return bool(value)
        elif var_type == int:
            try:
                return int(value)
            except (ValueError, TypeError):
                return default
        
        return value
    
    def get_all(self) -> Dict[str, str]:
        """获取所有环境变量"""
        return self._env_data.copy()
    
    def set(self, key: str, value: str):
        """设置环境变量"""
        self._env_data[key] = value
        os.environ[key] = value
    
    def reload(self):
        """重新加载环境变量"""
        self._env_data = {}
        self._load_env()
    
    # 常用配置快捷方法
    def get_appium_host(self) -> str:
        """获取Appium服务器地址"""
        return self.get("APPIUM_HOST", "127.0.0.1")
    
    def get_appium_port(self) -> int:
        """获取Appium服务器端口"""
        return self.get("APPIUM_PORT", 4723, int)
    
    def get_appium_url(self) -> str:
        """获取Appium完整URL"""
        host = self.get_appium_host()
        port = self.get_appium_port()
        return f"http://{host}:{port}/wd/hub"
    
    def get_android_udid(self) -> str:
        """获取Android设备UDID"""
        return self.get("ANDROID_UDID", "")
    
    def get_ios_udid(self) -> str:
        """获取iOS设备UDID"""
        return self.get("IOS_UDID", "")
    
    def get_log_level(self) -> str:
        """获取日志级别"""
        return self.get("LOG_LEVEL", "INFO")
    
    def get_report_dir(self) -> str:
        """获取报告目录"""
        return self.get("REPORT_DIR", "reports")
    
    def is_parallel(self) -> bool:
        """是否并行执行"""
        return self.get("PARALLEL", False, bool)
    
    def get_max_workers(self) -> int:
        """获取最大工作线程数"""
        return self.get("MAX_WORKERS", 2, int)
    
    def get_retry_count(self) -> int:
        """获取重试次数"""
        return self.get("RETRY_COUNT", 1, int)


def get_env_config(env_file: Optional[str] = None) -> EnvConfig:
    """获取环境变量配置实例"""
    return EnvConfig(env_file)


# 便捷函数
def get_env(key: str, default: Any = None) -> str:
    """获取环境变量"""
    return get_env_config().get(key, default)


def load_env(env_file: Optional[str] = None):
    """加载环境变量文件"""
    config = get_env_config(env_file)
    return config.get_all()

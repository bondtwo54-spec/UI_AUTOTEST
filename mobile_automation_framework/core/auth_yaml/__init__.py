"""
认证配置模块
提供测试账号、API密钥等敏感信息的管理
注意：auth.yaml 不应提交到版本控制
"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class AuthConfig:
    """认证配置管理器"""
    
    _instance = None
    _auth_data = {}
    
    def __new__(cls, auth_file: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, auth_file: Optional[str] = None):
        if self._initialized:
            return
        
        self.auth_file = auth_file or self._get_default_auth_file()
        self._load_auth()
        self._initialized = True
    
    def _get_default_auth_file(self) -> str:
        """获取默认认证文件路径"""
        current_dir = Path(__file__).parent
        return str(current_dir / "auth.yaml")
    
    def _load_auth(self):
        """加载认证配置文件"""
        if os.path.exists(self.auth_file):
            try:
                with open(self.auth_file, 'r', encoding='utf-8') as f:
                    self._auth_data = yaml.safe_load(f) or {}
            except Exception as e:
                print(f"加载认证配置文件失败: {e}")
                self._auth_data = {}
        else:
            print(f"认证配置文件不存在: {self.auth_file}")
            self._auth_data = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取认证项，支持点号分隔的嵌套键
        例如: get("test_accounts.valid_user.phone")
        """
        keys = key.split('.')
        value = self._auth_data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """获取整个配置节"""
        return self._auth_data.get(section, {})
    
    def get_test_account(self, account_type: str = "valid_user") -> Dict[str, str]:
        """
        获取测试账号
        
        Args:
            account_type: 账号类型 (valid_user, wrong_password, empty_phone, empty_password, invalid_phone)
        
        Returns:
            Dict包含 phone, password, nickname 等信息
        """
        return self.get(f"test_accounts.{account_type}", {})
    
    def get_env_config(self, env: str = "dev") -> Dict[str, Any]:
        """
        获取指定环境的配置
        
        Args:
            env: 环境名称 (dev, test, staging, prod)
        """
        return self.get(f"environments.{env}", {})
    
    def get_service_config(self, service_name: str) -> Dict[str, Any]:
        """
        获取第三方服务配置
        
        Args:
            service_name: 服务名称 (browserstack, saucelabs, notification)
        """
        return self.get(f"services.{service_name}", {})
    
    def reload(self):
        """重新加载配置"""
        self._load_auth()
    
    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return self._auth_data.copy()


def get_auth_config(auth_file: Optional[str] = None) -> AuthConfig:
    """获取认证配置实例"""
    return AuthConfig(auth_file)


# 便捷函数
def get_test_account(account_type: str = "valid_user") -> Dict[str, str]:
    """获取测试账号"""
    return get_auth_config().get_test_account(account_type)


def get_env_config(env: str = "dev") -> Dict[str, Any]:
    """获取环境配置"""
    return get_auth_config().get_env_config(env)


def get_service_config(service_name: str) -> Dict[str, Any]:
    """获取服务配置"""
    return get_auth_config().get_service_config(service_name)

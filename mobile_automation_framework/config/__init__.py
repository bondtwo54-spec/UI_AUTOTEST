"""
配置模块
"""
from .settings import (
    ConfigManager,
    AppiumConfig,
    AndroidCapabilities,
    IOSCapabilities,
    LogConfig,
    ReportConfig,
    TestConfig,
    get_config,
    reset_config,
)

__all__ = [
    'ConfigManager',
    'AppiumConfig',
    'AndroidCapabilities',
    'IOSCapabilities',
    'LogConfig',
    'ReportConfig',
    'TestConfig',
    'get_config',
    'reset_config',
]

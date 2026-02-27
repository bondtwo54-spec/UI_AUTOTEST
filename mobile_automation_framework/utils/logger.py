"""
日志系统
支持文件日志、控制台日志、级别控制、格式化输出
"""
import os
import sys
import logging
import colorlog
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Optional


class ColoredFormatter(colorlog.ColoredFormatter):
    """带颜色的日志格式化器"""
    
    def __init__(self, fmt: str, **kwargs):
        super().__init__(
            fmt,
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'red,bg_white',
            },
            secondary_log_colors={},
            style='%',
            **kwargs
        )


class LoggerManager:
    """日志管理器 - 单例模式"""
    _instance: Optional['LoggerManager'] = None
    _loggers: dict = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.log_dir = Path("logs")
        self.log_level = logging.INFO
        self.console_enabled = True
        self.file_enabled = True
        self.format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        self.colored_format = "%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s%(reset)s"
        self.max_bytes = 10 * 1024 * 1024  # 10MB
        self.backup_count = 5
        
        self._initialized = True
    
    def setup(self, 
              log_dir: str = "logs",
              level: str = "INFO",
              console_enabled: bool = True,
              file_enabled: bool = True,
              format_string: Optional[str] = None,
              max_bytes: int = 10 * 1024 * 1024,
              backup_count: int = 5):
        """配置日志系统"""
        self.log_dir = Path(log_dir)
        self.log_level = getattr(logging, level.upper(), logging.INFO)
        self.console_enabled = console_enabled
        self.file_enabled = file_enabled
        if format_string:
            self.format_string = format_string
            self.colored_format = f"%(log_color)s{format_string}%(reset)s"
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        
        # 创建日志目录
        if self.file_enabled:
            self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def get_logger(self, name: str = "mobile_automation") -> logging.Logger:
        """获取或创建日志记录器"""
        if name in self._loggers:
            return self._loggers[name]
        
        logger = logging.getLogger(name)
        logger.setLevel(self.log_level)
        
        # 避免重复添加handler
        if logger.handlers:
            return logger
        
        # 控制台处理器
        if self.console_enabled:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.log_level)
            console_formatter = ColoredFormatter(self.colored_format)
            console_handler.setFormatter(console_formatter)
            logger.addHandler(console_handler)
        
        # 文件处理器
        if self.file_enabled:
            log_file = self.log_dir / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=self.max_bytes,
                backupCount=self.backup_count,
                encoding='utf-8'
            )
            file_handler.setLevel(self.log_level)
            file_formatter = logging.Formatter(self.format_string)
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
            
            # 错误日志单独文件
            error_file = self.log_dir / f"{name}_error_{datetime.now().strftime('%Y%m%d')}.log"
            error_handler = RotatingFileHandler(
                error_file,
                maxBytes=self.max_bytes,
                backupCount=self.backup_count,
                encoding='utf-8'
            )
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(file_formatter)
            logger.addHandler(error_handler)
        
        # 防止日志向上传播
        logger.propagate = False
        
        self._loggers[name] = logger
        return logger
    
    def set_level(self, level: str):
        """动态设置日志级别"""
        self.log_level = getattr(logging, level.upper(), logging.INFO)
        for logger in self._loggers.values():
            logger.setLevel(self.log_level)
            for handler in logger.handlers:
                handler.setLevel(self.log_level)


# 便捷函数
def get_logger(name: str = "mobile_automation") -> logging.Logger:
    """获取日志记录器"""
    return LoggerManager().get_logger(name)


def setup_logging(**kwargs):
    """配置日志系统"""
    LoggerManager().setup(**kwargs)


class TestLog:
    """测试用例日志装饰器/上下文管理器"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or get_logger()
    
    def __call__(self, func):
        """作为装饰器使用"""
        def wrapper(*args, **kwargs):
            test_name = func.__name__
            self.logger.info(f"=" * 50)
            self.logger.info(f"开始执行测试: {test_name}")
            self.logger.info(f"测试描述: {func.__doc__ or '无'}")
            try:
                result = func(*args, **kwargs)
                self.logger.info(f"测试通过: {test_name}")
                return result
            except Exception as e:
                self.logger.error(f"测试失败: {test_name} - {str(e)}")
                raise
            finally:
                self.logger.info(f"=" * 50)
        return wrapper
    
    def __enter__(self):
        """作为上下文管理器使用"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_val:
            self.logger.error(f"发生异常: {exc_val}")


class StepLogger:
    """步骤日志记录器 - 用于记录测试步骤"""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or get_logger()
        self.step_count = 0
    
    def step(self, description: str):
        """记录测试步骤"""
        self.step_count += 1
        self.logger.info(f"[步骤 {self.step_count}] {description}")
    
    def sub_step(self, description: str):
        """记录子步骤"""
        self.logger.info(f"  └─ {description}")
    
    def info(self, message: str):
        """记录信息"""
        self.logger.info(message)
    
    def debug(self, message: str):
        """记录调试信息"""
        self.logger.debug(message)
    
    def warning(self, message: str):
        """记录警告"""
        self.logger.warning(message)
    
    def error(self, message: str):
        """记录错误"""
        self.logger.error(message)
    
    def reset(self):
        """重置步骤计数"""
        self.step_count = 0

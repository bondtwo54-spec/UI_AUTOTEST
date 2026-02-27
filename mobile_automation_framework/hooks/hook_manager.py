"""
Hook系统 - 插件化扩展机制
支持自定义Hook点，事件监听，前置/后置处理
"""
import inspect
from typing import Callable, List, Dict, Any, Optional
from enum import Enum, auto
from functools import wraps
import traceback


class HookPoint(Enum):
    """Hook挂载点"""
    # 驱动生命周期
    BEFORE_DRIVER_INIT = auto()
    AFTER_DRIVER_INIT = auto()
    BEFORE_DRIVER_QUIT = auto()
    AFTER_DRIVER_QUIT = auto()
    
    # 测试生命周期
    BEFORE_TEST = auto()
    AFTER_TEST = auto()
    BEFORE_SUITE = auto()
    AFTER_SUITE = auto()
    
    # 用例执行
    BEFORE_CASE = auto()
    AFTER_CASE = auto()
    CASE_SUCCESS = auto()
    CASE_FAILURE = auto()
    CASE_SKIP = auto()
    
    # 步骤执行
    BEFORE_STEP = auto()
    AFTER_STEP = auto()
    STEP_SUCCESS = auto()
    STEP_FAILURE = auto()
    
    # 元素操作
    BEFORE_FIND_ELEMENT = auto()
    AFTER_FIND_ELEMENT = auto()
    BEFORE_CLICK = auto()
    AFTER_CLICK = auto()
    BEFORE_SEND_KEYS = auto()
    AFTER_SEND_KEYS = auto()
    
    # 截图
    BEFORE_SCREENSHOT = auto()
    AFTER_SCREENSHOT = auto()
    
    # 报告
    BEFORE_REPORT = auto()
    AFTER_REPORT = auto()


class HookPriority:
    """Hook优先级"""
    HIGHEST = 0
    HIGH = 10
    NORMAL = 50
    LOW = 90
    LOWEST = 100


class HookContext:
    """Hook上下文"""
    
    def __init__(self, hook_point: HookPoint, **kwargs):
        self.hook_point = hook_point
        self.data = kwargs
        self.cancelled = False
        self.result = None
        self.exception = None
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取上下文数据"""
        return self.data.get(key, default)
    
    def set(self, key: str, value: Any):
        """设置上下文数据"""
        self.data[key] = value
    
    def cancel(self):
        """取消后续执行"""
        self.cancelled = True


class Hook:
    """Hook包装器"""
    
    def __init__(self, 
                 point: HookPoint,
                 func: Callable,
                 priority: int = HookPriority.NORMAL,
                 once: bool = False,
                 condition: Optional[Callable] = None):
        self.point = point
        self.func = func
        self.priority = priority
        self.once = once
        self.condition = condition
        self.executed = False
    
    def should_execute(self, context: HookContext) -> bool:
        """判断是否应该执行"""
        if self.once and self.executed:
            return False
        if self.condition and not self.condition(context):
            return False
        return True
    
    def execute(self, context: HookContext) -> Any:
        """执行Hook"""
        try:
            self.executed = True
            # 检查函数签名
            sig = inspect.signature(self.func)
            if len(sig.parameters) == 0:
                return self.func()
            else:
                return self.func(context)
        except Exception as e:
            context.exception = e
            raise


class HookManager:
    """Hook管理器 - 单例模式"""
    _instance: Optional['HookManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._hooks: Dict[HookPoint, List[Hook]] = {point: [] for point in HookPoint}
        self._initialized = True
    
    def register(self, 
                 point: HookPoint,
                 priority: int = HookPriority.NORMAL,
                 once: bool = False,
                 condition: Optional[Callable] = None):
        """
        注册Hook装饰器
        
        用法:
            @hook_manager.register(HookPoint.BEFORE_TEST)
            def my_hook(context):
                print("Before test")
        """
        def decorator(func: Callable) -> Callable:
            hook = Hook(point, func, priority, once, condition)
            self._hooks[point].append(hook)
            # 按优先级排序
            self._hooks[point].sort(key=lambda h: h.priority)
            return func
        return decorator
    
    def unregister(self, point: HookPoint, func: Callable):
        """注销Hook"""
        self._hooks[point] = [
            h for h in self._hooks[point] 
            if h.func != func
        ]
    
    def clear(self, point: Optional[HookPoint] = None):
        """清除Hook"""
        if point:
            self._hooks[point].clear()
        else:
            for hooks in self._hooks.values():
                hooks.clear()
    
    def execute(self, point: HookPoint, **kwargs) -> HookContext:
        """
        执行指定挂载点的所有Hook
        
        Returns:
            HookContext: 执行上下文，包含执行结果
        """
        context = HookContext(point, **kwargs)
        hooks = self._hooks[point].copy()
        
        for hook in hooks:
            if context.cancelled:
                break
            
            if not hook.should_execute(context):
                continue
            
            try:
                result = hook.execute(context)
                if result is not None:
                    context.result = result
            except Exception as e:
                print(f"Hook执行失败 [{point.name}]: {e}")
                traceback.print_exc()
                context.exception = e
        
        return context
    
    def execute_around(self, 
                       before_point: HookPoint,
                       after_point: HookPoint,
                       func: Callable,
                       **kwargs):
        """
        在Hook包围中执行函数
        
        用法:
            result = hook_manager.execute_around(
                HookPoint.BEFORE_CASE,
                HookPoint.AFTER_CASE,
                lambda: test_case.run()
            )
        """
        # 执行前置Hook
        before_ctx = self.execute(before_point, **kwargs)
        if before_ctx.cancelled:
            return before_ctx.result
        
        try:
            # 执行主体函数
            result = func()
            
            # 执行后置Hook（成功）
            self.execute(after_point, 
                        result=result, 
                        success=True,
                        **kwargs)
            return result
            
        except Exception as e:
            # 执行后置Hook（失败）
            self.execute(after_point,
                        exception=e,
                        success=False,
                        **kwargs)
            raise


# 全局Hook管理器实例
hook_manager = HookManager()


# 便捷装饰器
def before_test(priority: int = HookPriority.NORMAL):
    """测试前Hook"""
    return hook_manager.register(HookPoint.BEFORE_TEST, priority)


def after_test(priority: int = HookPriority.NORMAL):
    """测试后Hook"""
    return hook_manager.register(HookPoint.AFTER_TEST, priority)


def before_case(priority: int = HookPriority.NORMAL):
    """用例前Hook"""
    return hook_manager.register(HookPoint.BEFORE_CASE, priority)


def after_case(priority: int = HookPriority.NORMAL):
    """用例后Hook"""
    return hook_manager.register(HookPoint.AFTER_CASE, priority)


def on_failure(priority: int = HookPriority.NORMAL):
    """失败时Hook"""
    return hook_manager.register(HookPoint.CASE_FAILURE, priority)


def before_step(priority: int = HookPriority.NORMAL):
    """步骤前Hook"""
    return hook_manager.register(HookPoint.BEFORE_STEP, priority)


def after_step(priority: int = HookPriority.NORMAL):
    """步骤后Hook"""
    return hook_manager.register(HookPoint.AFTER_STEP, priority)


# 内置Hook示例
class BuiltinHooks:
    """内置Hook集合"""
    
    @staticmethod
    def register_all():
        """注册所有内置Hook"""
        BuiltinHooks._register_logging_hooks()
        BuiltinHooks._register_timing_hooks()
        BuiltinHooks._register_screenshot_hooks()
    
    @staticmethod
    def _register_logging_hooks():
        """注册日志Hook"""
        from ..utils.logger import get_logger
        logger = get_logger()
        
        @hook_manager.register(HookPoint.BEFORE_CASE)
        def log_case_start(ctx):
            case_name = ctx.get('case_name', 'Unknown')
            logger.info(f"[HOOK] 开始执行用例: {case_name}")
        
        @hook_manager.register(HookPoint.AFTER_CASE)
        def log_case_end(ctx):
            case_name = ctx.get('case_name', 'Unknown')
            success = ctx.get('success', True)
            logger.info(f"[HOOK] 用例执行结束: {case_name}, 结果: {'成功' if success else '失败'}")
        
        @hook_manager.register(HookPoint.CASE_FAILURE)
        def log_case_failure(ctx):
            case_name = ctx.get('case_name', 'Unknown')
            exception = ctx.get('exception')
            logger.error(f"[HOOK] 用例失败: {case_name}, 错误: {exception}")
    
    @staticmethod
    def _register_timing_hooks():
        """注册计时Hook"""
        import time
        _timers = {}
        
        @hook_manager.register(HookPoint.BEFORE_CASE)
        def start_timer(ctx):
            case_name = ctx.get('case_name', 'unknown')
            _timers[case_name] = time.time()
        
        @hook_manager.register(HookPoint.AFTER_CASE)
        def end_timer(ctx):
            case_name = ctx.get('case_name', 'unknown')
            if case_name in _timers:
                duration = time.time() - _timers[case_name]
                ctx.set('duration', duration)
                del _timers[case_name]
    
    @staticmethod
    def _register_screenshot_hooks():
        """注册截图Hook"""
        @hook_manager.register(HookPoint.CASE_FAILURE)
        def auto_screenshot(ctx):
            """失败自动截图"""
            driver = ctx.get('driver')
            if driver:
                try:
                    screenshot = driver.get_screenshot_as_png()
                    ctx.set('screenshot', screenshot)
                except:
                    pass

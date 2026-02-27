"""
执行引擎
测试执行、并发控制、重试机制、报告生成
"""
import os
import sys
import time
import traceback
from typing import List, Optional, Callable, Dict, Any, Type
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime

from ..utils.logger import get_logger, StepLogger
from ..utils.reporter import ReportManager, TestStatus, TestCase
from ..hooks.hook_manager import hook_manager, HookPoint, BuiltinHooks
from ..drivers.driver_manager import get_driver_manager


@dataclass
class TestResult:
    """测试结果"""
    name: str
    status: TestStatus
    duration: float = 0.0
    message: str = ""
    traceback: str = ""
    screenshot: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)


class TestRunner:
    """
    测试执行引擎
    支持顺序执行、并发执行、失败重试
    """
    
    def __init__(self, 
                 report_dir: str = "reports",
                 report_title: str = "移动端自动化测试报告",
                 max_workers: int = 1,
                 retry_count: int = 0):
        """
        初始化测试执行器
        
        Args:
            report_dir: 报告输出目录
            report_title: 报告标题
            max_workers: 最大并发数（1表示顺序执行）
            retry_count: 失败重试次数
        """
        self.report_manager = ReportManager(report_dir, report_title)
        self.logger = get_logger()
        self.step_logger = StepLogger(self.logger)
        self.max_workers = max_workers
        self.retry_count = retry_count
        self.results: List[TestResult] = []
        
        # 注册内置Hook
        BuiltinHooks.register_all()
    
    def run(self, 
           test_cases: List[Callable],
           suite_name: str = "测试套件",
           suite_description: str = "") -> List[TestResult]:
        """
        执行测试用例
        
        Args:
            test_cases: 测试用例函数列表
            suite_name: 套件名称
            suite_description: 套件描述
        
        Returns:
            List[TestResult]: 执行结果列表
        """
        self.results = []
        
        # 执行套件前置Hook
        hook_manager.execute(HookPoint.BEFORE_SUITE,
                           suite_name=suite_name,
                           test_count=len(test_cases))
        
        # 开始报告套件
        self.report_manager.start_suite(suite_name, suite_description)
        
        self.logger.info(f"=" * 60)
        self.logger.info(f"开始执行测试套件: {suite_name}")
        self.logger.info(f"用例数量: {len(test_cases)}")
        self.logger.info(f"并发数: {self.max_workers}")
        self.logger.info(f"重试次数: {self.retry_count}")
        self.logger.info(f"=" * 60)
        
        start_time = time.time()
        
        try:
            if self.max_workers > 1:
                # 并发执行
                self._run_parallel(test_cases)
            else:
                # 顺序执行
                self._run_sequential(test_cases)
        finally:
            # 结束套件
            self.report_manager.end_suite()
            
            # 生成报告
            self._generate_reports()
            
            # 执行套件后置Hook
            hook_manager.execute(HookPoint.AFTER_SUITE,
                               suite_name=suite_name,
                               results=self.results,
                               duration=time.time() - start_time)
            
            # 输出汇总
            self._print_summary(time.time() - start_time)
        
        return self.results
    
    def _run_sequential(self, test_cases: List[Callable]):
        """顺序执行测试用例"""
        for test_case in test_cases:
            self._execute_with_retry(test_case)
    
    def _run_parallel(self, test_cases: List[Callable]):
        """并发执行测试用例"""
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_case = {
                executor.submit(self._execute_with_retry, tc): tc 
                for tc in test_cases
            }
            
            for future in as_completed(future_to_case):
                test_case = future_to_case[future]
                try:
                    future.result()
                except Exception as e:
                    self.logger.error(f"并发执行出错: {test_case.__name__} - {e}")
    
    def _execute_with_retry(self, test_case: Callable):
        """带重试的执行"""
        case_name = getattr(test_case, '__name__', str(test_case))
        last_exception = None
        
        for attempt in range(self.retry_count + 1):
            if attempt > 0:
                self.logger.warning(f"第 {attempt} 次重试: {case_name}")
                time.sleep(1)  # 重试间隔
            
            try:
                result = self._execute_single(test_case)
                self.results.append(result)
                return result
            except Exception as e:
                last_exception = e
                if attempt < self.retry_count:
                    self.logger.warning(f"用例失败，准备重试: {case_name} - {e}")
                else:
                    self.logger.error(f"用例最终失败: {case_name} - {e}")
        
        # 所有重试都失败
        result = TestResult(
            name=case_name,
            status=TestStatus.FAIL,
            message=str(last_exception),
            traceback=traceback.format_exc()
        )
        self.results.append(result)
        return result
    
    def _execute_single(self, test_case: Callable) -> TestResult:
        """执行单个测试用例"""
        case_name = getattr(test_case, '__name__', str(test_case))
        description = getattr(test_case, '__doc__', '') or ''
        tags = getattr(test_case, 'tags', [])
        
        self.logger.info(f"\n{'='*50}")
        self.logger.info(f"执行用例: {case_name}")
        self.logger.info(f"描述: {description}")
        self.logger.info(f"{'='*50}")
        
        # 开始报告用例
        self.report_manager.start_case(case_name, description, tags)
        
        start_time = time.time()
        
        try:
            # 执行前置Hook
            hook_ctx = hook_manager.execute(HookPoint.BEFORE_CASE,
                                          case_name=case_name,
                                          description=description)
            
            if hook_ctx.cancelled:
                self.logger.warning(f"用例被Hook取消: {case_name}")
                self.report_manager.end_case(TestStatus.SKIP)
                return TestResult(name=case_name, status=TestStatus.SKIP)
            
            # 执行测试
            test_case()
            
            duration = time.time() - start_time
            
            # 执行成功Hook
            hook_manager.execute(HookPoint.CASE_SUCCESS,
                               case_name=case_name,
                               duration=duration)
            
            # 结束报告
            self.report_manager.end_case(TestStatus.PASS)
            
            self.logger.info(f"✓ 用例通过: {case_name} ({duration:.2f}s)")
            
            return TestResult(
                name=case_name,
                status=TestStatus.PASS,
                duration=duration
            )
            
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            error_trace = traceback.format_exc()
            
            # 尝试截图
            screenshot = None
            try:
                driver_mgr = get_driver_manager()
                if driver_mgr.get_driver():
                    screenshot = driver_mgr.take_screenshot(f"fail_{case_name}")
            except:
                pass
            
            # 执行失败Hook
            hook_manager.execute(HookPoint.CASE_FAILURE,
                               case_name=case_name,
                               exception=e,
                               duration=duration,
                               screenshot=screenshot)
            
            # 结束报告
            self.report_manager.end_case(
                TestStatus.FAIL,
                error_message=error_msg,
                error_traceback=error_trace
            )
            
            self.logger.error(f"✗ 用例失败: {case_name}")
            self.logger.error(f"错误: {error_msg}")
            
            return TestResult(
                name=case_name,
                status=TestStatus.FAIL,
                duration=duration,
                message=error_msg,
                traceback=error_trace,
                screenshot=screenshot
            )
            
        finally:
            # 执行后置Hook
            hook_manager.execute(HookPoint.AFTER_CASE,
                               case_name=case_name)
    
    def _generate_reports(self):
        """生成报告"""
        try:
            # 执行报告前置Hook
            hook_manager.execute(HookPoint.BEFORE_REPORT,
                               report_manager=self.report_manager)
            
            # 生成HTML报告
            html_path = self.report_manager.generate_html_report()
            self.logger.info(f"HTML报告已生成: {html_path}")
            
            # 生成JSON报告
            json_path = self.report_manager.generate_json_report()
            self.logger.info(f"JSON报告已生成: {json_path}")
            
            # 执行报告后置Hook
            hook_manager.execute(HookPoint.AFTER_REPORT,
                               html_path=html_path,
                               json_path=json_path)
            
        except Exception as e:
            self.logger.error(f"生成报告失败: {e}")
    
    def _print_summary(self, total_duration: float):
        """打印执行汇总"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == TestStatus.PASS)
        failed = sum(1 for r in self.results if r.status == TestStatus.FAIL)
        skipped = sum(1 for r in self.results if r.status == TestStatus.SKIP)
        errors = sum(1 for r in self.results if r.status == TestStatus.ERROR)
        
        pass_rate = (passed / total * 100) if total > 0 else 0
        
        self.logger.info(f"\n{'='*60}")
        self.logger.info("测试执行汇总")
        self.logger.info(f"{'='*60}")
        self.logger.info(f"总用例数: {total}")
        self.logger.info(f"通过: {passed} ✓")
        self.logger.info(f"失败: {failed} ✗")
        self.logger.info(f"跳过: {skipped} ⚠")
        self.logger.info(f"错误: {errors} ✗")
        self.logger.info(f"通过率: {pass_rate:.1f}%")
        self.logger.info(f"总耗时: {total_duration:.2f}s")
        self.logger.info(f"{'='*60}")


class TestSuiteBuilder:
    """测试套件构建器"""
    
    def __init__(self):
        self.test_cases: List[Callable] = []
        self.setup_func: Optional[Callable] = None
        self.teardown_func: Optional[Callable] = None
        self.setup_each_func: Optional[Callable] = None
        self.teardown_each_func: Optional[Callable] = None
    
    def add_test(self, test_func: Callable) -> 'TestSuiteBuilder':
        """添加测试用例"""
        self.test_cases.append(test_func)
        return self
    
    def add_tests(self, test_funcs: List[Callable]) -> 'TestSuiteBuilder':
        """批量添加测试用例"""
        self.test_cases.extend(test_funcs)
        return self
    
    def setup(self, func: Callable) -> 'TestSuiteBuilder':
        """设置套件前置"""
        self.setup_func = func
        return self
    
    def teardown(self, func: Callable) -> 'TestSuiteBuilder':
        """设置套件后置"""
        self.teardown_func = func
        return self
    
    def setup_each(self, func: Callable) -> 'TestSuiteBuilder':
        """设置每个用例前置"""
        self.setup_each_func = func
        return self
    
    def teardown_each(self, func: Callable) -> 'TestSuiteBuilder':
        """设置每个用例后置"""
        self.teardown_each_func = func
        return self
    
    def build(self) -> List[Callable]:
        """构建测试用例列表（包装setup/teardown）"""
        wrapped_tests = []
        
        for test in self.test_cases:
            def make_wrapped(t):
                def wrapped():
                    # 每个用例前置
                    if self.setup_each_func:
                        self.setup_each_func()
                    
                    try:
                        t()
                    finally:
                        # 每个用例后置
                        if self.teardown_each_func:
                            self.teardown_each_func()
                
                wrapped.__name__ = t.__name__
                wrapped.__doc__ = t.__doc__
                return wrapped
            
            wrapped_tests.append(make_wrapped(test))
        
        return wrapped_tests


# 装饰器
def testcase(tags: List[str] = None):
    """测试用例装饰器"""
    def decorator(func: Callable) -> Callable:
        func.tags = tags or []
        return func
    return decorator


def skip(reason: str = ""):
    """跳过用例装饰器"""
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            raise Exception(f"用例被跳过: {reason}")
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator

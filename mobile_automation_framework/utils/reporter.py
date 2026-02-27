"""
测试报告系统
支持HTML报告生成、截图嵌入、数据统计
"""
import os
import json
import base64
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum


class TestStatus(Enum):
    """测试状态"""
    PASS = "pass"
    FAIL = "fail"
    SKIP = "skip"
    ERROR = "error"


@dataclass
class TestStep:
    """测试步骤"""
    name: str
    status: TestStatus
    duration: float = 0.0
    screenshot: Optional[str] = None
    message: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class TestCase:
    """测试用例"""
    name: str
    description: str = ""
    status: TestStatus = TestStatus.PASS
    duration: float = 0.0
    start_time: str = ""
    end_time: str = ""
    steps: List[TestStep] = field(default_factory=list)
    error_message: str = ""
    error_traceback: str = ""
    tags: List[str] = field(default_factory=list)
    
    @property
    def step_count(self) -> int:
        return len(self.steps)
    
    @property
    def pass_count(self) -> int:
        return sum(1 for s in self.steps if s.status == TestStatus.PASS)
    
    @property
    def fail_count(self) -> int:
        return sum(1 for s in self.steps if s.status == TestStatus.FAIL)


@dataclass
class TestSuite:
    """测试套件"""
    name: str
    description: str = ""
    test_cases: List[TestCase] = field(default_factory=list)
    start_time: str = ""
    end_time: str = ""
    
    @property
    def duration(self) -> float:
        return sum(tc.duration for tc in self.test_cases)
    
    @property
    def total(self) -> int:
        return len(self.test_cases)
    
    @property
    def passed(self) -> int:
        return sum(1 for tc in self.test_cases if tc.status == TestStatus.PASS)
    
    @property
    def failed(self) -> int:
        return sum(1 for tc in self.test_cases if tc.status == TestStatus.FAIL)
    
    @property
    def skipped(self) -> int:
        return sum(1 for tc in self.test_cases if tc.status == TestStatus.SKIP)
    
    @property
    def errors(self) -> int:
        return sum(1 for tc in self.test_cases if tc.status == TestStatus.ERROR)
    
    @property
    def pass_rate(self) -> float:
        if self.total == 0:
            return 0.0
        return (self.passed / self.total) * 100


class ReportManager:
    """报告管理器"""
    
    def __init__(self, output_dir: str = "reports", title: str = "测试报告"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.title = title
        self.suites: List[TestSuite] = []
        self.current_suite: Optional[TestSuite] = None
        self.current_case: Optional[TestCase] = None
        self.screenshots_dir = self.output_dir / "screenshots"
        self.screenshots_dir.mkdir(exist_ok=True)
    
    def start_suite(self, name: str, description: str = ""):
        """开始测试套件"""
        suite = TestSuite(
            name=name,
            description=description,
            start_time=datetime.now().isoformat()
        )
        self.suites.append(suite)
        self.current_suite = suite
    
    def end_suite(self):
        """结束测试套件"""
        if self.current_suite:
            self.current_suite.end_time = datetime.now().isoformat()
            self.current_suite = None
    
    def start_case(self, name: str, description: str = "", tags: List[str] = None):
        """开始测试用例"""
        if not self.current_suite:
            self.start_suite("Default Suite")
        
        case = TestCase(
            name=name,
            description=description,
            start_time=datetime.now().isoformat(),
            tags=tags or []
        )
        self.current_suite.test_cases.append(case)
        self.current_case = case
    
    def end_case(self, status: TestStatus = TestStatus.PASS, 
                 error_message: str = "", error_traceback: str = ""):
        """结束测试用例"""
        if self.current_case:
            self.current_case.end_time = datetime.now().isoformat()
            self.current_case.status = status
            self.current_case.error_message = error_message
            self.current_case.error_traceback = error_traceback
            
            # 计算持续时间
            if self.current_case.start_time and self.current_case.end_time:
                start = datetime.fromisoformat(self.current_case.start_time)
                end = datetime.fromisoformat(self.current_case.end_time)
                self.current_case.duration = (end - start).total_seconds()
            
            self.current_case = None
    
    def add_step(self, name: str, status: TestStatus = TestStatus.PASS,
                 screenshot_path: Optional[str] = None, message: str = ""):
        """添加测试步骤"""
        if self.current_case:
            # 处理截图路径
            screenshot_data = None
            if screenshot_path and Path(screenshot_path).exists():
                screenshot_data = self._encode_screenshot(screenshot_path)
            
            step = TestStep(
                name=name,
                status=status,
                screenshot=screenshot_data,
                message=message
            )
            self.current_case.steps.append(step)
    
    def _encode_screenshot(self, path: str) -> str:
        """将截图编码为base64"""
        with open(path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')
    
    def save_screenshot(self, screenshot_data: bytes, name: str) -> str:
        """保存截图并返回路径"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{name}_{timestamp}.png"
        filepath = self.screenshots_dir / filename
        
        with open(filepath, 'wb') as f:
            f.write(screenshot_data)
        
        return str(filepath)
    
    def generate_html_report(self, filename: str = "report.html") -> str:
        """生成HTML报告"""
        report_file = self.output_dir / filename
        
        html_content = self._build_html()
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(report_file)
    
    def generate_json_report(self, filename: str = "report.json") -> str:
        """生成JSON报告"""
        report_file = self.output_dir / filename
        
        data = {
            "title": self.title,
            "generated_at": datetime.now().isoformat(),
            "summary": self._get_summary(),
            "suites": [asdict(suite) for suite in self.suites]
        }
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        
        return str(report_file)
    
    def _get_summary(self) -> Dict[str, Any]:
        """获取汇总统计"""
        total = sum(s.total for s in self.suites)
        passed = sum(s.passed for s in self.suites)
        failed = sum(s.failed for s in self.suites)
        skipped = sum(s.skipped for s in self.suites)
        errors = sum(s.errors for s in self.suites)
        
        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "errors": errors,
            "pass_rate": round((passed / total * 100), 2) if total > 0 else 0,
            "duration": sum(s.duration for s in self.suites)
        }
    
    def _build_html(self) -> str:
        """构建HTML报告内容"""
        summary = self._get_summary()
        
        # CSS 样式（使用普通字符串避免 f-string 转义问题）
        css_styles = """
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5; 
            color: #333;
            line-height: 1.6;
        }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        .header { 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white; 
            padding: 30px; 
            border-radius: 10px; 
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .header h1 { font-size: 28px; margin-bottom: 10px; }
        .summary { 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px; 
            margin-bottom: 20px;
        }
        .summary-card { 
            background: white; 
            padding: 20px; 
            border-radius: 8px; 
            text-align: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            transition: transform 0.2s;
        }
        .summary-card:hover { transform: translateY(-2px); }
        .summary-card .number { font-size: 32px; font-weight: bold; margin-bottom: 5px; }
        .summary-card .label { color: #666; font-size: 14px; }
        .pass { color: #52c41a; }
        .fail { color: #ff4d4f; }
        .skip { color: #faad14; }
        .error { color: #f5222d; }
        .suite { 
            background: white; 
            margin-bottom: 20px; 
            border-radius: 8px; 
            overflow: hidden;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .suite-header { 
            background: #f8f9fa; 
            padding: 15px 20px; 
            border-bottom: 1px solid #e8e8e8;
            cursor: pointer;
        }
        .suite-header h3 { font-size: 18px; color: #333; }
        .suite-stats { 
            display: flex; 
            gap: 20px; 
            margin-top: 8px;
            font-size: 14px;
            color: #666;
        }
        .case { 
            border-bottom: 1px solid #f0f0f0;
            transition: background 0.2s;
        }
        .case:hover { background: #fafafa; }
        .case-header { 
            padding: 15px 20px;
            display: flex;
            align-items: center;
            gap: 15px;
            cursor: pointer;
        }
        .status-badge { 
            padding: 4px 12px; 
            border-radius: 12px; 
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
        }
        .status-pass { background: #f6ffed; color: #52c41a; border: 1px solid #b7eb8f; }
        .status-fail { background: #fff2f0; color: #ff4d4f; border: 1px solid #ffccc7; }
        .status-skip { background: #fffbe6; color: #faad14; border: 1px solid #ffe58f; }
        .status-error { background: #fff2f0; color: #f5222d; border: 1px solid #ffccc7; }
        .case-name { flex: 1; font-weight: 500; }
        .case-duration { color: #999; font-size: 14px; }
        .case-details { 
            padding: 0 20px 20px;
            display: none;
        }
        .case-details.show { display: block; }
        .steps { margin-top: 15px; }
        .step { 
            display: flex; 
            align-items: center;
            gap: 10px;
            padding: 10px;
            background: #f8f9fa;
            border-radius: 4px;
            margin-bottom: 8px;
        }
        .step-status { 
            width: 8px; 
            height: 8px; 
            border-radius: 50%;
        }
        .step-status.pass { background: #52c41a; }
        .step-status.fail { background: #ff4d4f; }
        .screenshot { 
            max-width: 100%; 
            margin-top: 10px;
            border-radius: 4px;
            border: 1px solid #d9d9d9;
        }
        .error-info { 
            background: #fff2f0; 
            border: 1px solid #ffccc7;
            padding: 15px;
            border-radius: 4px;
            margin-top: 10px;
            color: #cf1322;
        }
        .toggle-icon { 
            width: 20px; 
            height: 20px;
            transition: transform 0.2s;
        }
        .toggle-icon.expanded { transform: rotate(90deg); }
        .progress-bar { 
            width: 100%; 
            height: 8px; 
            background: #f0f0f0;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 10px;
        }
        .progress-fill { 
            height: 100%; 
            background: linear-gradient(90deg, #52c41a, #95de64);
            transition: width 0.3s;
        }
        """
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.title}</title>
    <style>{css_styles}</style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{self.title}</h1>
            <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="summary">
            <div class="summary-card">
                <div class="number">{summary['total']}</div>
                <div class="label">总用例</div>
            </div>
            <div class="summary-card">
                <div class="number pass">{summary['passed']}</div>
                <div class="label">通过</div>
            </div>
            <div class="summary-card">
                <div class="number fail">{summary['failed']}</div>
                <div class="label">失败</div>
            </div>
            <div class="summary-card">
                <div class="number skip">{summary['skipped']}</div>
                <div class="label">跳过</div>
            </div>
            <div class="summary-card">
                <div class="number error">{summary['errors']}</div>
                <div class="label">错误</div>
            </div>
            <div class="summary-card">
                <div class="number">{summary['pass_rate']}%</div>
                <div class="label">通过率</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {summary['pass_rate']}%"></div>
                </div>
            </div>
        </div>
"""
        
        # 添加测试套件
        for suite in self.suites:
            html += self._build_suite_html(suite)
        
        html += """
    </div>
    <script>
        function toggleCase(header) {
            const details = header.nextElementSibling;
            const icon = header.querySelector('.toggle-icon');
            details.classList.toggle('show');
            icon.classList.toggle('expanded');
        }
        
        function toggleSuite(header) {
            const cases = header.nextElementSibling;
            if (cases) {
                cases.style.display = cases.style.display === 'none' ? 'block' : 'none';
            }
        }
    </script>
</body>
</html>
"""
        return html
    
    def _build_suite_html(self, suite: TestSuite) -> str:
        """构建套件HTML"""
        html = f"""
        <div class="suite">
            <div class="suite-header" onclick="toggleSuite(this)">
                <h3>{suite.name}</h3>
                <div class="suite-stats">
                    <span>总用例: {suite.total}</span>
                    <span class="pass">通过: {suite.passed}</span>
                    <span class="fail">失败: {suite.failed}</span>
                    <span>耗时: {suite.duration:.2f}s</span>
                </div>
            </div>
            <div class="cases">
"""
        for case in suite.test_cases:
            html += self._build_case_html(case)
        
        html += """
            </div>
        </div>
"""
        return html
    
    def _build_case_html(self, case: TestCase) -> str:
        """构建用例HTML"""
        status_class = f"status-{case.status.value}"
        status_text = case.status.value.upper()
        
        html = f"""
        <div class="case">
            <div class="case-header" onclick="toggleCase(this)">
                <svg class="toggle-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <path d="M9 18l6-6-6-6"/>
                </svg>
                <span class="status-badge {status_class}">{status_text}</span>
                <span class="case-name">{case.name}</span>
                <span class="case-duration">{case.duration:.2f}s</span>
            </div>
            <div class="case-details">
                <p><strong>描述:</strong> {case.description or '无'}</p>
                <p><strong>标签:</strong> {', '.join(case.tags) if case.tags else '无'}</p>
"""
        if case.error_message:
            html += f"""
                <div class="error-info">
                    <strong>错误信息:</strong><br>
                    {case.error_message}<br><br>
                    <pre>{case.error_traceback}</pre>
                </div>
"""
        
        if case.steps:
            html += '<div class="steps"><strong>执行步骤:</strong>'
            for step in case.steps:
                step_status = "pass" if step.status == TestStatus.PASS else "fail"
                html += f"""
                <div class="step">
                    <div class="step-status {step_status}"></div>
                    <span>{step.name}</span>
                </div>
"""
                if step.screenshot:
                    html += f'<img class="screenshot" src="data:image/png;base64,{step.screenshot}" alt="截图">'
            html += '</div>'
        
        html += """
            </div>
        </div>
"""
        return html

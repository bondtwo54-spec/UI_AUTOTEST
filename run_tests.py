"""
测试执行入口
支持多种执行方式：命令行、配置文件、代码调用
"""
import os
import sys
import argparse
from pathlib import Path

from pages import logout_page, LoginPage, HomePage
from pages.cloud_restore_page import CloudRestorePage
from mobile_automation_framework.pages.cloud_restore_page import CloudRestorePage
from pages.logout_page import LogoutPage
from pages.setting_page import SettingPage
from utils.ontext import TestContext
import time
# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from mobile_automation_framework.config.settings import get_config
from mobile_automation_framework.utils.logger import setup_logging, get_logger
from mobile_automation_framework.core.test_runner import TestRunner
from mobile_automation_framework.drivers.driver_manager import get_driver_manager


def run_with_config(config_file: str = None):
    """使用配置文件执行测试"""
    # 加载配置
    config = get_config(config_file)

    # 设置日志
    setup_logging(
        log_dir=config.log.log_dir,
        level=config.log.level,
        console_enabled=config.log.console_enabled,
        file_enabled=config.log.file_enabled
    )

    logger = get_logger()
    logger.info("=" * 60)
    logger.info("移动端自动化测试框架启动")
    logger.info("=" * 60)

    # 导入测试用例
    from mobile_automation_framework.tests.test_login import TestLogin
    from mobile_automation_framework.tests.test_home import TestHome

    # 创建测试用例列表
    test_cases = []

    # 示例：添加测试方法
    driver_mgr = get_driver_manager()
    driver = driver_mgr.create_driver(platform="android")

    # 创建测试实例并收集用例
    login_test = TestLogin()
    home_test = TestHome()

    #创建测试上下文
    ctx = TestContext(driver)

    login_page = LoginPage(driver)
    home_page = HomePage(driver)


    # 这里简化处理，实际应该使用测试发现机制
    # 示例用例函数
    def test_login_success2():
        """测试正常登录"""
        login_page.login("13511110001", "qwer1234")
        time.sleep(3)
        assert home_page.is_on_home_page(), "登录失败"

    def test_login_success1():
        """测试登录成功"""
        try:
            ctx.setup()
            print("\n📝 [Test] 执行 test_login_success")
            ctx.login_page.login("13511110001", "qwer1234")
            time.sleep(3)
            assert ctx.home_page.is_on_home_page(), "登录失败"
            print("✓ [Test] 登录成功")
        except Exception as e:
            ctx.mark_test_failed()
            raise e
        finally:
            ctx.teardown()

    def test_login_success():
        from mobile_automation_framework.pages.login_page import LoginPage
        from mobile_automation_framework.pages.home_page import HomePage
        page = LoginPage(driver)
        page.login("13511110001", "qwer1234")
        # 2. 等待跳转
        import time
        time.sleep(3)
        home_page = HomePage(driver)
        sitting_page = SettingPage(driver)
        logout_page=LogoutPage(driver)
        #home_page.wait_for_page_loaded()

        # 处理所有弹框
        popup_count = home_page.handle_all_popups()
        print(f"✓ 步骤2：处理了 {popup_count} 个弹框")
        home_page.click_settings()
        time.sleep(3)
        sitting_page.click_phone()
        time.sleep(3)
        logout_page.click_exit()
        popup_count = logout_page.handle_all_popups()
        print(f"✓ 步骤2：处理了 {popup_count} 个弹框")
        assert home_page.is_on_home_page() == True



    def test_home_display():
        from mobile_automation_framework.pages.home_page import HomePage
        page = HomePage(driver)
        assert page.is_element_exist(page.SEARCH_BOX)

    test_cases = [test_login_success2]
    #test_cases = [test_login_success1,test_login_success, test_home_display]

    # 创建执行器并运行
    runner = TestRunner(
        report_dir=config.report.output_dir,
        report_title=config.report.title,
        max_workers=config.test.max_workers if config.test.parallel else 1,
        retry_count=config.test.retry_count
    )

    try:
        results = runner.run(
            test_cases=test_cases,
            suite_name="回归测试套件"
        )

        # 返回执行结果
        failed_count = sum(1 for r in results if r.status.value == "fail")
        return failed_count == 0

    finally:
        driver_mgr.quit_all()


def run_pytest(test_path: str = "mobile_automation_framework/tests"):
    """使用pytest执行测试"""
    import subprocess

    cmd = [
        "python", "-m", "pytest",
        test_path,
        "-v",
        "--html=reports/pytest_report.html",
        "--self-contained-html",
        "-n", "auto"  # 并行执行
    ]

    result = subprocess.run(cmd)
    return result.returncode == 0


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="移动端自动化测试执行器")
    parser.add_argument(
        "-c", "--config",
        default="config.yaml",
        help="配置文件路径"
    )
    parser.add_argument(
        "-p", "--platform",
        choices=["android", "ios"],
        default="android",
        help="测试平台"
    )
    parser.add_argument(
        "--pytest",
        action="store_true",
        help="使用pytest执行"
    )
    parser.add_argument(
        "--path",
        default="mobile_automation_framework/tests",
        help="测试用例路径"
    )

    args = parser.parse_args()

    if args.pytest:
        success = run_pytest(args.path)
    else:
        success = run_with_config(args.config)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

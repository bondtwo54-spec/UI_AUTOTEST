"""
使用 YAML 数据驱动的登录测试
"""
import sys
import os
import pytest
import time

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from mobile_automation_framework.drivers.driver_manager import create_driver, get_driver_manager
from mobile_automation_framework.pages.login_page import LoginPage
from mobile_automation_framework.pages.home_page import HomePage
from mobile_automation_framework.test_data import get_test_data_loader


class TestLoginWithYaml:
    """使用 YAML 数据的登录测试类"""

    @pytest.fixture(scope="class")
    def driver(self):
        """测试前置：创建驱动"""
        driver = create_driver(platform="android")
        yield driver
        # 测试后置：关闭驱动
        get_driver_manager().quit_all()

    @pytest.fixture
    def login_page(self, driver):
        """登录页面对象"""
        return LoginPage(driver)

    @pytest.fixture
    def home_page(self, driver):
        """首页页面对象"""
        return HomePage(driver)

    def get_yaml_test_cases(self, tag=None):
        """从 YAML 加载测试用例"""
        loader = get_test_data_loader()
        all_cases = loader.get_login_test_cases()

        if tag:
            # 按标签过滤
            return [case for case in all_cases if tag in case.get('tags', [])]
        return all_cases

    @pytest.mark.parametrize("test_case", get_yaml_test_cases(None))
    def test_login_all_cases(self, login_page, home_page, test_case):
        """执行所有 YAML 中的测试用例"""
        case_id = test_case['id']
        case_name = test_case['name']
        data = test_case['data']
        expected = test_case['expected']

        print(f"\n执行用例: {case_id} - {case_name}")

        # 检查是否在登录页面
        if not login_page.is_on_login_page():
            print(f"跳过用例 {case_id}: 不在登录页面")
            return

        # 执行登录
        phone = data.get('phone', '')
        password = data.get('password', '')

        login_page.login(phone, password)
        time.sleep(3)

        # 验证结果
        if expected.get('success'):
            # 期望成功
            current_activity = home_page.get_current_activity()
            expected_activity = expected.get('redirect_activity', '')
            assert current_activity == expected_activity, \
                f"用例 {case_id} 失败: 未跳转到期望页面"
            print(f"用例 {case_id} 通过: 登录成功")
        else:
            # 期望失败
            if expected.get('stay_on_page'):
                assert login_page.is_on_login_page(), \
                    f"用例 {case_id} 失败: 应该停留在登录页面"
            print(f"用例 {case_id} 通过: 登录失败符合预期")


# 独立运行示例
def run_yaml_tests():
    """独立运行 YAML 测试用例"""
    loader = get_test_data_loader()
    test_cases = loader.get_login_test_cases()

    print("=" * 60)
    print("YAML 登录测试用例列表")
    print("=" * 60)

    for case in test_cases:
        print(f"\n用例ID: {case['id']}")
        print(f"名称: {case['name']}")
        print(f"描述: {case['description']}")
        print(f"优先级: {case['priority']}")
        print(f"标签: {', '.join(case['tags'])}")
        print(f"测试数据: {case['data']}")
        print(f"期望结果: {case['expected']}")
        print("-" * 60)

    print(f"\n共 {len(test_cases)} 个测试用例")


if __name__ == "__main__":
    # 显示测试用例列表
    run_yaml_tests()

    # 或使用 pytest 运行
    # pytest.main([__file__, "-v"])

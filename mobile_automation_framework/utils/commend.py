# fix_all_imports.py
import os

project_root = r"C:\Users\Asus\PycharmProjects\sync-QA"

# 需要修复的文件列表
files_to_fix = [
    os.path.join(project_root, "mobile_automation_framework", "core", "base_page.py"),
    os.path.join(project_root, "mobile_automation_framework", "pages", "login_page.py"),
    os.path.join(project_root, "mobile_automation_framework", "pages", "home_page.py"),
    os.path.join(project_root, "mobile_automation_framework", "pages", "cloud_restore_page.py"),
]

# 添加 pages 目录下的所有 py 文件
pages_dir = os.path.join(project_root, "mobile_automation_framework", "pages")
if os.path.exists(pages_dir):
    for file in os.listdir(pages_dir):
        if file.endswith('.py') and file != '__init__.py':
            files_to_fix.append(os.path.join(pages_dir, file))

# 替换规则
replacements = [
    # base_page.py 中的导入
    ("from ..drivers.driver_manager import get_driver_manager",
     "from mobile_automation_framework.drivers.driver_manager import get_driver_manager"),

    # 页面文件中的相对导入
    ("from ..core.base_page import BasePage, ElementLocator",
     "from mobile_automation_framework.core.base_page import BasePage, ElementLocator"),
    ("from core.base_page import BasePage, ElementLocator",
     "from mobile_automation_framework.core.base_page import BasePage, ElementLocator"),
    ("from .base_page import BasePage, ElementLocator",
     "from mobile_automation_framework.core.base_page import BasePage, ElementLocator"),
]

for file_path in files_to_fix:
    if not os.path.exists(file_path):
        print(f"文件不存在: {file_path}")
        continue

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original_content = content
    for old, new in replacements:
        content = content.replace(old, new)

    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"已修复: {file_path}")
    else:
        print(f"无需修复: {file_path}")

print("\n修复完成！")
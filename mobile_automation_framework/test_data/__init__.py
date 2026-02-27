"""
测试数据模块
存放 YAML/JSON 格式的测试数据文件
"""
import os
import yaml
import json
from pathlib import Path
from typing import Dict, Any, List, Optional


class TestDataLoader:
    """测试数据加载器"""
    
    def __init__(self, data_dir: Optional[str] = None):
        if data_dir is None:
            self.data_dir = Path(__file__).parent
        else:
            self.data_dir = Path(data_dir)
    
    def load_yaml(self, filename: str) -> Any:
        """加载 YAML 文件"""
        filepath = self.data_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"测试数据文件不存在: {filepath}")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def load_json(self, filename: str) -> Any:
        """加载 JSON 文件"""
        filepath = self.data_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"测试数据文件不存在: {filepath}")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_login_test_cases(self) -> List[Dict[str, Any]]:
        """获取登录测试用例"""
        data = self.load_yaml("login_test_cases.yaml")
        return data.get("test_cases", [])
    
    def get_test_data(self, name: str) -> Any:
        """获取指定名称的测试数据"""
        # 尝试 YAML
        yaml_file = self.data_dir / f"{name}.yaml"
        if yaml_file.exists():
            return self.load_yaml(f"{name}.yaml")
        
        # 尝试 JSON
        json_file = self.data_dir / f"{name}.json"
        if json_file.exists():
            return self.load_json(f"{name}.json")
        
        raise FileNotFoundError(f"未找到测试数据文件: {name}.yaml 或 {name}.json")


def get_test_data_loader() -> TestDataLoader:
    """获取测试数据加载器实例"""
    return TestDataLoader()

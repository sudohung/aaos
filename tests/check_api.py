#!/usr/bin/env python3
"""
API Key 检查脚本

验证 API Key 是否有效
"""

import requests
import sys
from pathlib import Path
import yaml


def check_api_key(config_path: str = None) -> tuple[bool, str]:
    """
    检查 API Key
    
    返回:
        (是否有效，消息)
    """
    # 加载配置
    if config_path:
        config_file = Path(config_path)
    else:
        config_file = Path("/home/hung/.openclaw/workspace/multi-agent-system/config/llm.yaml")
    
    if config_file.exists():
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            api_key = config.get('llm', {}).get('dashscope', {}).get('api_key', '')
    else:
        api_key = ""
    
    if not api_key or len(api_key) < 10:
        return False, "API Key 未配置"
    
    # 测试 API
    try:
        response = requests.post(
            "https://coding.dashscope.aliyuncs.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "qwen3.5-plus",
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 5
            },
            timeout=10
        )
        
        if response.status_code == 200:
            return True, "API Key 有效 ✅"
        elif response.status_code == 401:
            return False, "API Key 无效或已过期 ❌"
        elif response.status_code == 429:
            return False, "API 调用频率超限 ⚠️"
        else:
            return False, f"API 错误：{response.status_code}"
    except requests.Timeout:
        return False, "API 连接超时 ⏱️"
    except requests.ConnectionError:
        return False, "无法连接到 API 服务器 🌐"
    except Exception as e:
        return False, f"检查失败：{e}"


def main():
    """主入口"""
    print("\n" + "="*60)
    print("🔍 API Key 检查")
    print("="*60)
    
    valid, message = check_api_key()
    
    print(f"\n状态：{message}")
    
    if valid:
        print("\n✅ API Key 配置正确，可以正常使用")
    else:
        print("\n❌ API Key 配置有问题")
        print("\n📋 解决方法:")
        print("1. 编辑配置文件：config/llm.yaml")
        print("2. 填入有效的 API Key")
        print("3. 获取 API Key: https://dashscope.console.aliyun.com/")
    
    print("\n" + "="*60)
    
    sys.exit(0 if valid else 1)


if __name__ == "__main__":
    main()

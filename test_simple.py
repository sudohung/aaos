#!/usr/bin/env python3
"""最简单的测试"""

import requests

print("1. 测试导入...")
print("   ✅ 导入成功")

print("\n2. 测试 API 调用...")
api_key = "sk-sp-de6e887faf1f49acbad120766050fdd9"

try:
    print("   发送请求...")
    response = requests.post(
        "https://coding.dashscope.aliyuncs.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": "qwen3.5-plus",
            "messages": [{"role": "user", "content": "用 10 个字回答你好"}],
            "max_tokens": 50
        },
        timeout=60
    )
    print(f"   状态码：{response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        print(f"   ✅ 成功：{content}")
    else:
        print(f"   ❌ 失败：{response.text[:100]}")
except Exception as e:
    print(f"   ❌ 错误：{e}")

print("\n完成")

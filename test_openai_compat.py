#!/usr/bin/env python3
"""
测试 OpenAI 兼容格式的 API 调用
"""

import requests
import json

print("\n" + "="*60)
print("🧪 测试 OpenAI 兼容 API")
print("="*60)

# 配置
API_KEY = "sk-sp-de6e887faf1f49acbad120766050fdd9"
BASE_URL = "https://coding.dashscope.aliyuncs.com/compatible-mode/v1"  # OpenAI 兼容端点
MODEL = "qwen3.5-plus"

print(f"\n配置:")
print(f"  URL: {BASE_URL}")
print(f"  Model: {MODEL}")

# 测试 1: 简单调用
print("\n" + "-"*60)
print("测试 1: 简单对话")
print("-"*60)

try:
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": MODEL,
            "messages": [
                {"role": "user", "content": "用 10 个字回答你好"}
            ],
            "max_tokens": 50,
            "temperature": 0.7
        },
        timeout=30
    )
    
    print(f"状态码：{response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        print(f"✅ 成功：{content}")
    else:
        print(f"❌ 失败：{response.text[:200]}")
        
except Exception as e:
    print(f"❌ 错误：{e}")

# 测试 2: 系统提示
print("\n" + "-"*60)
print("测试 2: 带系统提示")
print("-"*60)

try:
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "你是一个简洁的助手。"},
                {"role": "user", "content": "用 5 个字说再见"}
            ],
            "max_tokens": 20
        },
        timeout=30
    )
    
    print(f"状态码：{response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        print(f"✅ 成功：{content}")
    else:
        print(f"❌ 失败：{response.text[:200]}")
        
except Exception as e:
    print(f"❌ 错误：{e}")

print("\n" + "="*60)
print("测试完成")
print("="*60)

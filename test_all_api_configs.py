#!/usr/bin/env python3
"""
请帮我测试哪个 API 配置能用

运行后请告诉我哪个成功了
"""

import requests
import sys

API_KEY = "sk-sp-de6e887faf1f49acbad120766050fdd9"

tests = [
    {
        "name": "测试 1: coding.dashscope (OpenAI 格式)",
        "url": "https://coding.dashscope.aliyuncs.com/v1/chat/completions",
        "json": {
            "model": "qwen3.5-plus",
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 5
        }
    },
    {
        "name": "测试 2: dashscope 原生格式",
        "url": "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
        "json": {
            "model": "qwen-plus",
            "input": {"messages": [{"role": "user", "content": "hi"}]},
            "parameters": {"max_tokens": 5}
        }
    },
    {
        "name": "测试 3: compatible-mode",
        "url": "https://coding.dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "json": {
            "model": "qwen3.5-plus",
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 5
        }
    }
]

print("\n" + "="*60)
print("🧪 API 配置测试")
print("="*60)

for i, test in enumerate(tests, 1):
    print(f"\n{i}. {test['name']}")
    print(f"   URL: {test['url']}")
    
    try:
        response = requests.post(
            test["url"],
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json=test["json"],
            timeout=10
        )
        
        print(f"   状态码：{response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if "choices" in data:
                print(f"   ✅ 成功：{data['choices'][0]['message']['content'][:50]}")
            elif "output" in data:
                print(f"   ✅ 成功：{data['output']['text'][:50]}")
            else:
                print(f"   ✅ 成功 (未知格式)")
        else:
            print(f"   ❌ 失败：{response.text[:100]}")
            
    except requests.Timeout:
        print(f"   ⏱️ 超时 (10 秒)")
    except Exception as e:
        print(f"   ❌ 错误：{e}")

print("\n" + "="*60)
print("测试完成")
print("="*60)
print("\n请告诉我哪个测试成功了，或者都失败了。")
print("如果都失败，请提供在其他工具能用的具体调用方式。")

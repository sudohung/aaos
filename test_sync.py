#!/usr/bin/env python3
"""同步版本测试 - 使用同步 httpx"""

import httpx
import yaml
from pathlib import Path

def test_sync():
    """同步测试"""
    print("=== 同步测试 ===")
    
    # 1. 加载配置
    config_file = Path("config/llm.yaml")
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    
    api_key = config["llm"]["dashscope"]["api_key"]
    base_url = config["llm"]["dashscope"]["base_url"]
    print(f"✅ 配置加载成功")
    
    # 2. 简单 prompt
    task = "现在是几点钟？简单回答即可。"
    full_prompt = f"你是一个研究专家。\n\n## 当前任务\n{task}\n\n请输出完整的执行结果："
    
    print(f"✅ prompt 长度：{len(full_prompt)}")
    
    # 3. 调用 LLM (同步)
    print("正在调用 LLM API...")
    
    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "qwen3.5-plus",
                    "messages": [{"role": "user", "content": full_prompt}],
                    "max_tokens": 8192,
                    "temperature": 0.7
                }
            )
        
        print(f"✅ API 响应状态码：{response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            output = data["choices"][0]["message"]["content"]
            print(f"✅ 输出长度：{len(output)}")
            print(f"\n输出内容:\n{output[:500]}")
        else:
            print(f"❌ API 错误：{response.text[:500]}")
    
    except Exception as e:
        print(f"❌ 异常：{e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_sync()

#!/usr/bin/env python3
"""快速测试 Agent 执行"""

import requests
import yaml
from pathlib import Path
import time

def test_agent_direct():
    """直接测试 Agent 执行流程"""
    print("=== 测试 Agent 执行 ===")
    
    # 1. 加载配置
    config_file = Path("config/llm.yaml")
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    
    api_key = config["llm"]["dashscope"]["api_key"]
    base_url = config["llm"]["dashscope"]["base_url"]
    print(f"✅ 配置加载成功")
    
    # 2. 构建 prompt
    prompt_file = Path("prompts/researcher.md")
    if prompt_file.exists():
        system_prompt = prompt_file.read_text(encoding='utf-8')
        print(f"✅ Prompt 文件加载成功，长度：{len(system_prompt)}")
    else:
        system_prompt = "你是一个研究专家"
        print("⚠️ 使用默认 prompt")
    
    task = "现在是几点钟？简单回答即可。"
    full_prompt = f"""{system_prompt}

## 当前任务
{task}

请输出完整的执行结果："""
    
    print(f"✅ 完整 prompt 长度：{len(full_prompt)}")
    
    # 3. 调用 LLM
    print("正在调用 LLM API...")
    start_time = time.time()
    
    try:
        response = requests.post(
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
            },
            timeout=30.0
        )
        
        elapsed = time.time() - start_time
        print(f"✅ API 响应状态码：{response.status_code} (耗时：{elapsed:.2f}秒)")
        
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
    test_agent_direct()

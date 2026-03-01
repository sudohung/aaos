#!/usr/bin/env python3
"""
多 Agent 系统 - 主入口 (优化版)

使用 subprocess + curl 调用阿里云百炼 API (解决 requests 超时问题)
"""

import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime


# ========== 配置 ==========

API_KEY = "sk-sp-de6e887faf1f49acbad120766050fdd9"
BASE_URL = "https://coding.dashscope.aliyuncs.com/v1"  # OpenAI 兼容端点
MODEL = "qwen3.5-plus"


# ========== Agent ==========

class SimpleAgent:
    """简化版 Agent (使用 curl 优化网络调用)"""
    
    def __init__(self, expert_type: str = "researcher"):
        self.expert_type = expert_type
        
        self.prompts = {
            "planner": "你是一个任务规划专家。请将任务分解为可执行的步骤。输出 JSON 格式。",
            "researcher": "你是一个研究专家。请提供专业的研究分析。",
            "coder": "你是一个编程专家。请编写高质量的代码。",
            "writer": "你是一个写作专家。请撰写清晰的文章。",
            "reviewer": "你是一个审核专家。请提供质量审核和反馈。"
        }
    
    def execute(self, task: str, timeout: int = 120, max_retries: int = 3) -> str:
        """执行任务 (使用 curl + subprocess，带重试)"""
        system_prompt = self.prompts.get(self.expert_type, "你是一个专业助手。")
        
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": task}
            ],
            "max_tokens": 4096,
            "temperature": 0.7
        }
        
        last_error = None
        
        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    print(f"   重试 {attempt}/{max_retries}...")
                
                # 使用 curl 调用 API (解决 requests 超时问题)
                curl_cmd = (
                    f'curl -s -X POST "{BASE_URL}/chat/completions" '
                    f'-H "Authorization: Bearer {API_KEY}" '
                    f'-H "Content-Type: application/json" '
                    f'-d \'{json.dumps(payload)}\' '
                    f'--max-time {timeout}'
                )
                
                result = subprocess.run(
                    curl_cmd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=timeout + 5  # 额外 5 秒缓冲
                )
                
                if result.returncode != 0:
                    raise RuntimeError(f"curl 错误：{result.stderr}")
                
                # 解析响应
                response_data = json.loads(result.stdout)
                
                if "choices" in response_data and len(response_data["choices"]) > 0:
                    return response_data["choices"][0]["message"]["content"]
                elif "error" in response_data:
                    raise RuntimeError(f"API 错误：{response_data['error']}")
                else:
                    raise RuntimeError(f"未知响应：{result.stdout[:200]}")
                
            except subprocess.TimeoutExpired:
                last_error = "超时"
                continue
            except json.JSONDecodeError as e:
                last_error = f"JSON 解析错误：{e}"
                break
            except Exception as e:
                last_error = str(e)
                break
        
        raise RuntimeError(f"API 调用失败 ({max_retries}次尝试): {last_error}")
    
    def close(self):
        """清理资源 (curl 无需清理)"""
        pass


# ========== Orchestrator ==========

class SimpleOrchestrator:
    """简化版编排器"""
    
    def __init__(self):
        self.workspace = Path("/home/hung/.openclaw/workspace/multi-agent-system")
        self.tasks_dir = self.workspace / "memory" / "tasks"
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
    
    def run(self, description: str) -> str:
        """运行任务"""
        agent = SimpleAgent("researcher")
        try:
            return agent.execute(description, timeout=120)
        finally:
            agent.close()
    
    def plan(self, description: str) -> list:
        """规划任务"""
        agent = SimpleAgent("planner")
        
        prompt = f"""请将以下任务分解为可执行的步骤：

任务：{description}

输出格式（JSON）：
{{
    "steps": [
        {{"expert": "researcher", "task": "..."}},
        {{"expert": "writer", "task": "..."}}
    ]
}}

只输出 JSON，不要其他内容。"""
        
        try:
            response = agent.execute(prompt, timeout=60)
            # 解析 JSON
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group())
                return plan.get("steps", [])
        except Exception as e:
            print(f"   规划失败：{e}，使用默认单步计划")
        finally:
            agent.close()
        
        return [{"expert": "researcher", "task": description}]


# ========== CLI ==========

def check_api() -> bool:
    """快速检查 API (使用 curl)"""
    print("\n🔍 检查 API 连接...")
    try:
        curl_cmd = (
            f'curl -s -X POST "{BASE_URL}/chat/completions" '
            f'-H "Authorization: Bearer {API_KEY}" '
            f'-H "Content-Type: application/json" '
            f'-d \'{{"model":"{MODEL}","messages":[{{"role":"user","content":"hi"}}],"max_tokens":5}}\' '
            f'--max-time 30'
        )
        
        result = subprocess.run(curl_cmd, shell=True, capture_output=True, text=True, timeout=35)
        
        if result.returncode != 0:
            print(f"   ❌ curl 错误：{result.stderr}")
            return False
        
        response_data = json.loads(result.stdout)
        
        if "choices" in response_data:
            print("   ✅ API 正常")
            return True
        elif "error" in response_data:
            print(f"   ❌ API 错误：{response_data['error']}")
            return False
        else:
            print(f"   ❌ 未知响应：{result.stdout[:200]}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"   ❌ 超时")
        return False
    except Exception as e:
        print(f"   ❌ 错误：{e}")
        return False


def cmd_submit(description: str):
    """提交任务"""
    print("\n" + "="*60)
    print("🤖 多 Agent 系统")
    print("="*60)
    
    # 检查 API
    if not check_api():
        print("\n📋 请检查:")
        print("1. API Key 是否有效")
        print("2. 网络连接是否正常")
        print("3. 防火墙设置")
        print("="*60)
        sys.exit(1)
    
    # 运行任务
    orchestrator = SimpleOrchestrator()
    
    try:
        print("\n🔍 规划任务...")
        steps = orchestrator.plan(description)
        print(f"   分解为 {len(steps)} 个步骤")
        
        print("\n⚙️  执行任务...")
        result = orchestrator.run(description)
        
        print("\n" + "="*60)
        print("📄 结果:")
        print("="*60)
        print(result[:2000])
        
        # 保存
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        result_file = orchestrator.tasks_dir / f"{task_id}.md"
        with open(result_file, 'w', encoding='utf-8') as f:
            f.write(f"# 任务结果\n\n**任务**: {description}\n\n{result}")
        
        print(f"\n💾 结果已保存：{result_file}")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ 错误：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def cmd_list():
    """列出任务"""
    print("\n" + "="*60)
    print("📋 任务列表")
    print("="*60)
    
    orchestrator = SimpleOrchestrator()
    tasks = list(orchestrator.tasks_dir.glob("task_*.md"))
    
    if not tasks:
        print("   暂无任务")
        return
    
    for i, task_file in enumerate(tasks[-10:], 1):
        print(f"   {i}. {task_file.stem}")
    
    print(f"\n总计：{len(tasks)} 个任务")


def cmd_help():
    """帮助"""
    print("""
🤖 多 Agent 编排系统

用法:
    python3 main.py <命令> [参数]

命令:
    submit <任务描述>    提交并运行任务
    list                 列出任务
    help                 显示帮助

示例:
    python3 main.py submit "研究 AI 行业趋势"
    python3 main.py list
    python3 main.py help

配置:
    API: https://coding.dashscope.aliyuncs.com/v1
    Model: qwen3.5-plus
""")


def main():
    """主入口"""
    if len(sys.argv) < 2:
        cmd_help()
        return
    
    command = sys.argv[1]
    
    if command == "submit":
        if len(sys.argv) < 3:
            print("❌ 请提供任务描述")
            return
        cmd_submit(" ".join(sys.argv[2:]))
    elif command == "list":
        cmd_list()
    elif command == "help":
        cmd_help()
    else:
        print(f"❌ 未知命令：{command}")
        cmd_help()


if __name__ == "__main__":
    main()

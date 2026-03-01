#!/usr/bin/env python3
"""
多 Agent 系统 - 简化版主入口

确保基本功能可用
"""

import asyncio
import sys
import json
import httpx
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any


# ========== 简化的 Agent 实现 ==========

class SimpleAgent:
    """简化版 Agent，直接调用 LLM API"""
    
    def __init__(self, expert_type: str = "researcher"):
        self.expert_type = expert_type
        self.api_key = "sk-sp-de6e887faf1f49acbad120766050fdd9"
        self.base_url = "https://coding.dashscope.aliyuncs.com/v1"
        self.model = "qwen3.5-plus"
        self.client = httpx.AsyncClient(timeout=60.0)
        
        # 专家 Prompt
        self.prompts = {
            "planner": "你是一个任务规划专家。请将任务分解为可执行的步骤。",
            "researcher": "你是一个研究专家。请提供专业的研究分析。",
            "coder": "你是一个编程专家。请编写高质量的代码。",
            "writer": "你是一个写作专家。请撰写清晰的文章。",
            "reviewer": "你是一个审核专家。请提供质量审核和反馈。"
        }
    
    async def execute(self, task: str) -> str:
        """执行任务"""
        system_prompt = self.prompts.get(self.expert_type, "你是一个专业助手。")
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": task}
        ]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 4096
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            raise RuntimeError(f"API 调用失败：{e}")
    
    async def close(self):
        await self.client.aclose()


# ========== 简化的编排器 ==========

class SimpleOrchestrator:
    """简化版编排器"""
    
    def __init__(self):
        self.workspace = Path("/home/hung/.openclaw/workspace/multi-agent-system")
        self.tasks_dir = self.workspace / "memory" / "tasks"
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
    
    async def run(self, description: str) -> str:
        """运行任务"""
        print(f"\n📋 任务：{description}")
        
        # 简单任务直接执行
        agent = SimpleAgent("researcher")
        
        try:
            print("⚙️  执行中...")
            result = await agent.execute(description)
            print("✅ 完成\n")
            return result
        finally:
            await agent.close()
    
    async def plan(self, description: str) -> list:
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
}}"""
        
        try:
            response = await agent.execute(prompt)
            # 解析 JSON
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group())
                return plan.get("steps", [])
        except:
            pass
        finally:
            await agent.close()
        
        # 默认单步
        return [{"expert": "researcher", "task": description}]


# ========== CLI 命令 ==========

async def cmd_submit(description: str):
    """提交并运行任务"""
    print("\n" + "="*60)
    print("🤖 多 Agent 系统")
    print("="*60)
    
    orchestrator = SimpleOrchestrator()
    
    try:
        # 规划任务
        print("\n🔍 规划任务...")
        steps = await orchestrator.plan(description)
        print(f"   分解为 {len(steps)} 个步骤")
        
        # 执行任务
        print("\n⚙️  执行任务...")
        result = await orchestrator.run(description)
        
        # 显示结果
        print("="*60)
        print("📄 结果:")
        print("="*60)
        print(result[:2000])
        
        # 保存结果
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        result_file = orchestrator.tasks_dir / f"{task_id}.md"
        with open(result_file, 'w', encoding='utf-8') as f:
            f.write(f"# 任务结果\n\n**任务**: {description}\n\n{result}")
        
        print(f"\n💾 结果已保存：{result_file}")
        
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
    
    for i, task_file in enumerate(tasks[-10:], 1):  # 最近 10 个
        print(f"   {i}. {task_file.stem}")
    
    print(f"\n总计：{len(tasks)} 个任务")


def cmd_status(task_id: str):
    """查询状态"""
    print("\n" + "="*60)
    print(f"📊 任务状态：{task_id}")
    print("="*60)
    
    orchestrator = SimpleOrchestrator()
    task_file = orchestrator.tasks_dir / f"{task_id}.md"
    
    if task_file.exists():
        content = task_file.read_text(encoding='utf-8')
        print(content[:1000])
    else:
        print(f"❌ 任务不存在：{task_id}")


def cmd_help():
    """显示帮助"""
    print("""
🤖 多 Agent 编排系统

用法:
    python3 main.py <命令> [参数]

命令:
    submit <任务描述>    提交并运行任务
    list                 列出所有任务
    status <task_id>     查询任务状态
    help                 显示帮助

示例:
    python3 main.py submit "研究 2026 年 AI 行业发展趋势"
    python3 main.py list
    python3 main.py status task_20260301_120000
    python3 main.py help

文档:
    README.md - 项目说明
    QUICKSTART.md - 快速入门
    docs/diagrams.md - 架构图
""")


async def main():
    """主入口"""
    if len(sys.argv) < 2:
        cmd_help()
        return
    
    command = sys.argv[1]
    
    if command == "submit":
        if len(sys.argv) < 3:
            print("❌ 错误：请提供任务描述")
            print("用法：python3 main.py submit \"任务描述\"")
            return
        description = " ".join(sys.argv[2:])
        await cmd_submit(description)
    
    elif command == "list":
        cmd_list()
    
    elif command == "status":
        if len(sys.argv) < 3:
            print("❌ 错误：请提供任务 ID")
            return
        cmd_status(sys.argv[2])
    
    elif command == "help":
        cmd_help()
    
    else:
        print(f"❌ 未知命令：{command}")
        cmd_help()


if __name__ == "__main__":
    asyncio.run(main())

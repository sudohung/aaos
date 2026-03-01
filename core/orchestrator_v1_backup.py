"""
任务编排器模块

负责任务分解、Agent 调度、执行监控
"""

import asyncio
import json
import yaml
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
import uuid

from .agent import Agent, AgentConfig, AgentContext, ExecutionResult, create_agent
from .dynamic_factory import DynamicAgentFactory
from .collaboration import A2ACollaborationHub, AutonomousAgent
from .memory import MemoryManager
from .self_correction import SelfCorrectionLoop, execute_with_self_correction


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskStep:
    """任务步骤"""
    step_index: int
    expert_type: str
    description: str
    output_name: str
    status: str = "pending"
    result: Optional[str] = None
    error: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


@dataclass
class TaskPlan:
    """任务计划"""
    task_id: str
    description: str
    steps: List[TaskStep] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    created_at: float = field(default_factory=datetime.now().timestamp)
    completed_at: Optional[float] = None
    result: Optional[str] = None
    error: Optional[str] = None


class Orchestrator:
    """任务编排器"""
    
    def __init__(
        self,
        workspace_dir: str = None,
        config_file: str = None
    ):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path("/home/hung/.openclaw/workspace")
        self.config_file = Path(config_file) if config_file else None
        
        self.tasks: Dict[str, TaskPlan] = {}
        self.agents: Dict[str, Agent] = {}
        
        # 记忆系统
        self.memory = MemoryManager(str(self.workspace_dir))
        
        # 自纠错系统
        self.self_correction = SelfCorrectionLoop(str(self.workspace_dir))
        
        # 加载配置
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """加载配置"""
        if self.config_file and self.config_file.exists():
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        
        # 默认配置
        default_config = {
            "llm": {
                "default_model": "CodingPlan/glm-5"
            },
            "agents": {
                "max_concurrent": 5,
                "timeout": 600
            }
        }
        
        return default_config
    
    async def submit_task(self, description: str) -> str:
        """
        提交任务
        
        参数:
            description: 任务描述
        
        返回:
            task_id: 任务 ID
        """
        task_id = f"task_{uuid.uuid4().hex[:12]}"
        
        task = TaskPlan(
            task_id=task_id,
            description=description
        )
        
        self.tasks[task_id] = task
        
        # 初始化记忆
        self.memory.init_task(task_id, description)
        
        # 保存任务状态
        await self._save_task_state(task)
        
        print(f"📋 任务已创建：{task_id}")
        print(f"描述：{description}")
        
        return task_id
    
    async def plan_task(self, task_id: str) -> TaskPlan:
        """
        规划任务（使用 LLM 分解）
        
        参数:
            task_id: 任务 ID
        
        返回:
            TaskPlan: 任务计划
        """
        task = self.tasks.get(task_id)
        if not task:
            raise ValueError(f"任务不存在：{task_id}")
        
        print(f"\n🔍 正在规划任务...")
        
        # 创建规划 Agent
        planner = create_agent("planner", task_id, str(self.workspace_dir))
        await planner.initialize()
        
        # 构建分解提示
        prompt = f"""请将以下任务分解为可执行的步骤：

任务：{task.description}

要求:
1. 每个步骤必须是具体可执行的动作
2. 指定每个步骤需要的专家类型（researcher/coder/writer/reviewer）
3. 定义每个步骤的预期输出

输出格式（JSON）：
{{
    "steps": [
        {{"expert": "researcher", "task": "...", "output": "..."}},
        {{"expert": "writer", "task": "...", "output": "..."}}
    ]
}}"""
        
        try:
            # 调用 LLM 分解
            result = await planner.execute(prompt)
            
            if result.success:
                # 解析 JSON
                import re
                json_match = re.search(r'\{.*\}', result.output, re.DOTALL)
                if json_match:
                    plan_data = json.loads(json_match.group())
                    steps_data = plan_data.get("steps", [])
                    
                    # 创建步骤对象
                    for i, step_data in enumerate(steps_data, 1):
                        step = TaskStep(
                            step_index=i,
                            expert_type=step_data.get("expert", "researcher"),
                            description=step_data.get("task", ""),
                            output_name=step_data.get("output", f"step_{i}.md")
                        )
                        task.steps.append(step)
                    
                    print(f"分解为 {len(task.steps)} 个步骤")
                else:
                    # 解析失败，创建默认单步计划
                    task.steps.append(TaskStep(
                        step_index=1,
                        expert_type="researcher",
                        description=task.description,
                        output_name="result.md"
                    ))
            else:
                # LLM 调用失败，使用默认计划
                task.steps.append(TaskStep(
                    step_index=1,
                    expert_type="researcher",
                    description=task.description,
                    output_name="result.md"
                ))
        
        except Exception as e:
            print(f"规划失败：{e}，使用默认计划")
            task.steps.append(TaskStep(
                step_index=1,
                expert_type="researcher",
                description=task.description,
                output_name="result.md"
            ))
        
        finally:
            await planner.cleanup()
        
        # 保存计划
        await self._save_task_state(task)
        
        return task
    
    async def execute_task(self, task_id: str) -> str:
        """
        执行任务
        
        参数:
            task_id: 任务 ID
        
        返回:
            str: 执行结果
        """
        task = self.tasks.get(task_id)
        if not task:
            raise ValueError(f"任务不存在：{task_id}")
        
        if not task.steps:
            await self.plan_task(task_id)
        
        print(f"\n⚙️  开始执行任务...")
        
        task.status = TaskStatus.RUNNING
        await self._save_task_state(task)
        
        previous_results = []
        
        for step in task.steps:
            print(f"\n📍 执行步骤 {step.step_index}/{len(task.steps)}: {step.expert_type} - {step.description[:50]}...")
            
            # 创建 Agent
            agent = create_agent(step.expert_type, task_id, str(self.workspace_dir))
            await agent.initialize()
            
            # 构建上下文
            context = AgentContext(
                task_id=task_id,
                step_index=step.step_index,
                previous_results=previous_results
            )
            
            # 执行步骤（带自纠错）
            step.started_at = datetime.now().timestamp()
            
            # 使用自纠错执行包装器
            result = await execute_with_self_correction(
                agent=agent,
                task=step.description,
                context=context,
                self_correction=self.self_correction,
                task_id=task_id,
                step_index=step.step_index
            )
            
            step.completed_at = datetime.now().timestamp()
            
            if result.success:
                step.status = "completed"
                step.result = result.output
                previous_results.append(result.output)
                
                # 保存步骤结果（双重保存：文件 + 记忆系统）
                await self._save_step_result(task_id, step)
                self.memory.add_step_result(
                    task_id, 
                    step.step_index, 
                    step.expert_type, 
                    result.output
                )
                
                # 保存纠正经验（如果有重试）
                if result.attempts > 1:
                    self.memory.save_lesson(
                        task_id,
                        f"步骤{step.step_index}经过{result.attempts}次尝试后成功：{step.description[:50]}...",
                        tags=["self_correction", "retry_success"]
                    )
                
                print(f"✅ 步骤 {step.step_index} 完成（尝试{result.attempts}次）")
            else:
                step.status = "failed"
                step.error = result.error
                task.status = TaskStatus.FAILED
                task.error = f"步骤 {step.step_index} 失败：{result.error}"
                
                # 保存失败经验
                self.memory.save_lesson(
                    task_id,
                    f"步骤{step.step_index}失败：{step.description[:50]}... 错误：{result.error[:200]}",
                    tags=["self_correction", "failure"]
                )
                
                await self._save_task_state(task)
                
                print(f"❌ 步骤 {step.step_index} 失败：{result.error}")
                return task.error
            
            await agent.cleanup()
        
        # 任务完成
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now().timestamp()
        task.result = previous_results[-1] if previous_results else ""
        
        # 保存任务经验到长期记忆
        self.memory.save_lesson(
            task_id,
            f"任务完成：{task.description[:100]}... 共{len(task.steps)}个步骤",
            tags=["completed", "task_summary"]
        )
        
        await self._save_task_state(task)
        
        print(f"\n✅ 任务完成！结果保存在：{self.workspace_dir}/multi-agent-system/memory/tasks/{task_id}/result.md")
        
        return task.result
    
    async def run(self, description: str) -> str:
        """
        一键运行任务（提交→规划→执行）
        
        参数:
            description: 任务描述
        
        返回:
            str: 执行结果
        """
        task_id = await self.submit_task(description)
        await self.plan_task(task_id)
        result = await self.execute_task(task_id)
        return result
    
    async def _save_task_state(self, task: TaskPlan):
        """保存任务状态"""
        task_dir = self.workspace_dir / "multi-agent-system" / "memory" / "tasks" / task.task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        state_file = task_dir / "state.json"
        with open(state_file, 'w', encoding='utf-8') as f:
            json.dump({
                "task_id": task.task_id,
                "description": task.description,
                "status": task.status.value,
                "created_at": task.created_at,
                "completed_at": task.completed_at,
                "result": task.result,
                "error": task.error,
                "steps": [asdict(s) for s in task.steps]
            }, f, indent=2, ensure_ascii=False)
    
    async def _save_step_result(self, task_id: str, step: TaskStep):
        """保存步骤结果"""
        task_dir = self.workspace_dir / "multi-agent-system" / "memory" / "tasks" / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        result_file = task_dir / step.output_name
        with open(result_file, 'w', encoding='utf-8') as f:
            f.write(f"# 步骤 {step.step_index}\n\n")
            f.write(f"**任务**: {step.description}\n\n")
            f.write(f"**状态**: {step.status}\n\n")
            f.write(f"**结果**:\n\n{step.result}")


# ========== CLI 入口 ==========

async def main():
    """CLI 入口"""
    import sys
    
    orchestrator = Orchestrator()
    
    if len(sys.argv) < 2:
        print("用法：python -m core.orchestrator <任务描述>")
        print("示例：python -m core.orchestrator \"研究 2026 年 AI 行业发展趋势\"")
        sys.exit(1)
    
    task_description = " ".join(sys.argv[1:])
    
    result = await orchestrator.run(task_description)
    
    print("\n" + "="*60)
    print("最终结果:")
    print("="*60)
    print(result)


if __name__ == "__main__":
    asyncio.run(main())

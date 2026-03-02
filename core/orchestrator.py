"""
任务编排器模块 (支持上下文管理)

负责任务分解、Agent 调度、执行监控、上下文管理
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

from .agent import AutoGenAgent as Agent, AgentConfig, AgentContext, ExecutionResult, create_agent
from .dynamic_factory import DynamicAgentFactory
from .collaboration import A2ACollaborationHub, AutonomousAgent
from .memory import MemoryManager
from .self_correction import SelfCorrectionLoop, execute_with_self_correction
from .context_manager import ContextManager, PrioritizedContext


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
    """任务编排器 (支持上下文管理)"""
    
    def __init__(
        self,
        workspace_dir: str = None,
        config_file: str = None,
        enable_context_management: bool = True
    ):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path("/home/hung/.openclaw/workspace")
        self.config_file = Path(config_file) if config_file else None
        
        self.tasks: Dict[str, TaskPlan] = {}
        self.agents: Dict[str, Agent] = {}
        
        # 记忆系统
        self.memory = MemoryManager(str(self.workspace_dir))
        
        # 自纠错系统
        self.self_correction = SelfCorrectionLoop(str(self.workspace_dir))
        
        # 上下文管理器 (新增)
        self.enable_context_management = enable_context_management
        self.context_manager = ContextManager(str(self.workspace_dir)) if enable_context_management else None
        
        # 动态 Agent 工厂
        self.agent_factory = DynamicAgentFactory(str(self.workspace_dir))
        
        # A2A 协作中心
        self.collaboration_hub = A2ACollaborationHub(str(self.workspace_dir))
        
        # 加载配置
        self.config = self._load_config()
        
        print(f"✅ 编排器已初始化 (上下文管理：{'启用' if enable_context_management else '禁用'})")
    
    def _load_config(self) -> Dict:
        """加载配置"""
        if self.config_file and self.config_file.exists():
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        
        return {}
    
    async def submit_task(self, description: str, context: Dict[str, Any] = None) -> str:
        """
        提交任务
        
        参数:
            description: 任务描述
            context: 初始上下文 (可选)
        
        返回:
            task_id: 任务 ID
        """
        task_id = f"task_{uuid.uuid4().hex[:12]}"
        
        task = TaskPlan(
            task_id=task_id,
            description=description
        )
        
        self.tasks[task_id] = task
        
        # 如果有初始上下文，共享到任务
        if context and self.context_manager:
            await self.context_manager.update_global_context(task_id, "initial_description", description)
            for key, value in context.items():
                await self.context_manager.update_global_context(task_id, key, value)
        
        # 保存任务状态
        await self._save_task_state(task)
        
        print(f"📋 任务已创建：{task_id}")
        print(f"描述：{description}")
        
        return task_id
    
    async def plan_task(self, task_id: str) -> TaskPlan:
        """
        规划任务
        
        参数:
            task_id: 任务 ID
        
        返回:
            TaskPlan: 任务计划
        """
        task = self.tasks.get(task_id)
        if not task:
            raise ValueError(f"任务不存在：{task_id}")
        
        print(f"\n🔍 正在规划任务...")
        
        # 使用 LLM 分解
        planner = create_agent("planner", task_id, str(self.workspace_dir))
        await planner.initialize()
        
        prompt = f"""请将以下任务分解为可执行的步骤：

任务：{task.description}

要求:
1. 每个步骤必须是具体可执行的动作
2. 指定每个步骤需要的专家类型（planner/researcher/coder/writer/reviewer）
3. 定义每个步骤的预期输出

输出格式（JSON）：
{{
    "steps": [
        {{"expert": "researcher", "task": "...", "output": "..."}},
        {{"expert": "writer", "task": "...", "output": "..."}}
    ]
}}"""
        
        try:
            result = await planner.execute(prompt)
            
            if result.success:
                import re
                json_match = re.search(r'\{.*\}', result.output, re.DOTALL)
                if json_match:
                    plan_data = json.loads(json_match.group())
                    steps_data = plan_data.get("steps", [])
                    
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
                    task.steps.append(TaskStep(
                        step_index=1,
                        expert_type="researcher",
                        description=task.description,
                        output_name="result.md"
                    ))
            else:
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
        
        await self._save_task_state(task)
        
        return task
    
    async def execute_task(self, task_id: str, resume_from_step: int = None) -> str:
        """
        执行任务 (支持恢复)
        
        参数:
            task_id: 任务 ID
            resume_from_step: 从哪一步恢复 (可选)
        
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
        
        # 恢复上下文 (如果有)
        context = None
        if self.context_manager and resume_from_step:
            print(f"🔄 从步骤 {resume_from_step} 恢复...")
            context = await self.context_manager.restore_from_snapshot(task_id)
            
            if not context:
                context = PrioritizedContext(task_id=task_id, step_index=resume_from_step)
        elif self.context_manager:
            context = PrioritizedContext(task_id=task_id)
        
        # 如果没有上下文，使用普通 AgentContext
        if not context:
            context = AgentContext(task_id=task_id)
        
        previous_results = getattr(context, 'previous_results', [])
        
        for step in task.steps:
            # 跳过已完成的步骤
            if resume_from_step and step.step_index < resume_from_step:
                continue
            
            print(f"\n📍 执行步骤 {step.step_index}/{len(task.steps)}: {step.expert_type} - {step.description[:50]}...")
            
            # 创建 Agent
            agent = create_agent(step.expert_type, task_id, str(self.workspace_dir))
            await agent.initialize()
            
            # 构建上下文
            if isinstance(context, PrioritizedContext):
                context.step_index = step.step_index
                agent_context = AgentContext(
                    task_id=task_id,
                    step_index=step.step_index,
                    previous_results=previous_results[-5:],  # 最近 5 步
                    shared_state=context.get_all()
                )
            else:
                agent_context = AgentContext(
                    task_id=task_id,
                    step_index=step.step_index,
                    previous_results=previous_results[-5:]
                )
            
            # 执行步骤 (带自纠错)
            step.started_at = datetime.now().timestamp()
            
            result = await execute_with_self_correction(
                agent=agent,
                task=step.description,
                context=agent_context,
                self_correction=self.self_correction,
                task_id=task_id,
                step_index=step.step_index
            )
            
            step.completed_at = datetime.now().timestamp()
            
            if result.success:
                step.status = "completed"
                step.result = result.output
                previous_results.append(result.output)
                
                # 更新上下文
                if isinstance(context, PrioritizedContext):
                    context.add(f"step_{step.step_index}_result", result.output, priority="normal")
                
                # 保存步骤结果
                await self._save_step_result(task_id, step)
                
                # 创建快照 (每 2 步)
                if self.context_manager and step.step_index % 2 == 0:
                    await self.context_manager.create_snapshot(task_id, context, ttl=7200)
                
                print(f"✅ 步骤 {step.step_index} 完成")
            else:
                step.status = "failed"
                step.error = result.error
                task.status = TaskStatus.FAILED
                task.error = f"步骤 {step.step_index} 失败：{result.error}"
                
                await self._save_task_state(task)
                
                print(f"❌ 步骤 {step.step_index} 失败：{result.error}")
                return task.error
            
            await agent.cleanup()
        
        # 任务完成
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now().timestamp()
        task.result = previous_results[-1] if previous_results else ""
        
        await self._save_task_state(task)
        
        # 保存最终上下文
        if self.context_manager:
            await self.context_manager.create_snapshot(task_id, context, ttl=86400)  # 24 小时
        
        print(f"\n✅ 任务完成！结果保存在：{self.workspace_dir}/memory/tasks/{task_id}/result.md")
        
        return task.result
    
    async def run(self, description: str, context: Dict[str, Any] = None) -> str:
        """
        一键运行任务（提交→规划→执行）
        
        参数:
            description: 任务描述
            context: 初始上下文 (可选)
        
        返回:
            str: 执行结果
        """
        task_id = await self.submit_task(description, context)
        await self.plan_task(task_id)
        result = await self.execute_task(task_id)
        return result
    
    async def resume_task(self, task_id: str, from_step: int = None) -> str:
        """
        恢复任务
        
        参数:
            task_id: 任务 ID
            from_step: 从哪一步恢复 (默认从最新快照)
        
        返回:
            str: 执行结果
        """
        if not self.context_manager:
            raise RuntimeError("上下文管理未启用")
        
        # 恢复上下文
        context = await self.context_manager.restore_from_snapshot(task_id)
        
        if not context:
            raise ValueError(f"找不到任务 {task_id} 的快照")
        
        # 从快照步骤继续
        resume_step = from_step or context.step_index + 1
        
        return await self.execute_task(task_id, resume_from_step=resume_step)
    
    async def _save_task_state(self, task: TaskPlan):
        """保存任务状态"""
        task_dir = self.workspace_dir / "memory" / "tasks" / task.task_id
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
        import re
        
        task_dir = self.workspace_dir / "memory" / "tasks" / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        # 标准化输出文件名为安全的 ASCII 字符
        # 将中文字符转换为拼音或简单的 step_N.md 格式
        safe_filename = re.sub(r'[^\w\-.]', '_', step.output_name)[:50]
        if not safe_filename.endswith('.md'):
            safe_filename = f"step_{step.step_index}.md"
        
        result_file = task_dir / safe_filename
        with open(result_file, 'w', encoding='utf-8') as f:
            f.write(f"# 步骤 {step.step_index}\n\n")
            f.write(f"**任务**: {step.description}\n\n")
            f.write(f"**状态**: {step.status}\n\n")
            f.write(f"**结果**:\n\n{step.result}")
    
    def get_context_metrics(self) -> Dict:
        """获取上下文指标"""
        if self.context_manager:
            return self.context_manager.get_metrics()
        return {"enabled": False}


# ========== CLI 入口 ==========

async def main():
    """CLI 入口"""
    import sys
    
    orch = Orchestrator(enable_context_management=True)
    
    if len(sys.argv) < 2:
        print("用法：python -m core.orchestrator <任务描述>")
        print("示例：python -m core.orchestrator \"研究 2026 年 AI 行业发展趋势\"")
        sys.exit(1)
    
    task_description = " ".join(sys.argv[1:])
    
    result = await orch.run(task_description)
    
    print("\n" + "="*60)
    print("最终结果:")
    print("="*60)
    print(result[:2000])
    
    # 显示上下文指标
    print("\n" + "="*60)
    print("上下文指标:")
    print("="*60)
    metrics = orch.get_context_metrics()
    for key, value in metrics.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    asyncio.run(main())

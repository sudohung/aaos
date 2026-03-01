"""
动态 Agent 工厂模块

支持运行时创建新专家类型
"""

import asyncio
import json
import uuid
import yaml
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field, asdict

from .agent import Agent, AgentConfig, AgentContext, ExecutionResult, DirectLLMRuntime


@dataclass
class ExpertDefinition:
    """专家定义"""
    id: str
    name: str
    description: str
    capabilities: List[str]
    prompt_template: str
    examples: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=datetime.now().timestamp)
    version: str = "1.0"
    status: str = "active"  # active | deprecated


class DynamicAgentFactory:
    """动态 Agent 工厂"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = Path(workspace_dir) or Path("/home/hung/.openclaw/workspace")
        self.experts_dir = self.workspace_dir / "multi-agent-system" / "experts"
        self.experts_dir.mkdir(parents=True, exist_ok=True)
        
        # 预定义专家
        self.builtin_experts = {
            "planner": "规划专家",
            "researcher": "研究专家",
            "coder": "编程专家",
            "writer": "写作专家",
            "reviewer": "审核专家"
        }
        
        # 动态专家缓存
        self.dynamic_experts: Dict[str, ExpertDefinition] = {}
        
        # 加载已有动态专家
        self._load_dynamic_experts()
    
    def _load_dynamic_experts(self):
        """加载已有动态专家"""
        for expert_file in self.experts_dir.glob("*.json"):
            try:
                with open(expert_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    expert = ExpertDefinition(**data)
                    if expert.status == "active":
                        self.dynamic_experts[expert.id] = expert
            except Exception as e:
                print(f"⚠️ 加载专家 {expert_file} 失败：{e}")
    
    async def create_expert_type(
        self,
        name: str,
        description: str,
        capabilities: List[str],
        examples: List[str] = None,
        task_context: str = None
    ) -> str:
        """
        创建新专家类型
        
        参数:
            name: 专家名称
            description: 专家描述
            capabilities: 能力列表
            examples: 示例任务列表
            task_context: 任务上下文（可选）
        
        返回:
            str: 专家类型 ID
        """
        print(f"\n🔧 创建新专家类型：{name}")
        
        # 1. 使用 LLM 生成 Prompt 模板
        print("1. 生成 Prompt 模板...")
        prompt_template = await self._generate_prompt_template(
            name, description, capabilities, task_context
        )
        
        # 2. 验证能力
        print("2. 验证能力...")
        valid = await self._validate_capabilities(prompt_template, capabilities, examples)
        
        if not valid:
            raise ValueError("能力验证失败")
        
        # 3. 生成专家 ID
        expert_id = f"expert_{name}_{uuid.uuid4().hex[:8]}"
        
        # 4. 创建专家定义
        expert = ExpertDefinition(
            id=expert_id,
            name=name,
            description=description,
            capabilities=capabilities,
            prompt_template=prompt_template,
            examples=examples or []
        )
        
        # 5. 保存到文件
        await self._save_expert(expert)
        
        # 6. 注册到缓存
        self.dynamic_experts[expert_id] = expert
        
        print(f"✅ 专家类型创建成功：{expert_id}")
        print(f"   名称：{name}")
        print(f"   能力：{', '.join(capabilities)}")
        
        return expert_id
    
    async def _generate_prompt_template(
        self,
        name: str,
        description: str,
        capabilities: List[str],
        task_context: str = None
    ) -> str:
        """使用 LLM 生成 Prompt 模板"""
        runtime = DirectLLMRuntime(str(self.workspace_dir))
        
        prompt = f"""你是一个专家系统设计师。请为以下专家角色设计一个专业的 Prompt 模板：

**专家名称**: {name}
**专家描述**: {description}
**核心能力**: {', '.join(capabilities)}
{f'**任务上下文**: {task_context}' if task_context else ''}

请设计一个 Prompt 模板，包含以下内容:
1. 角色定义（明确专家身份）
2. 核心职责（具体工作内容）
3. 能力要求（如何展现专业能力）
4. 输出规范（格式、风格要求）
5. 注意事项（边界和限制）

输出格式:
```markdown
# {name}

## 角色定义
...

## 核心职责
...

## 能力要求
...

## 输出规范
...

## 注意事项
...
```
"""
        
        config = AgentConfig(
            id="prompt_generator",
            name="Prompt 生成器",
            expert_type="writer",
            model="qwen3.5-plus",
            prompt_file="",
            timeout=60
        )
        
        result = await runtime.execute(prompt, AgentContext(task_id="prompt_gen"), config)
        
        if result.success:
            # 提取 markdown 内容
            import re
            match = re.search(r'```markdown\n(.+?)\n```', result.output, re.DOTALL)
            if match:
                return match.group(1).strip()
            return result.output.strip()
        else:
            # 使用默认模板
            return self._create_default_template(name, description, capabilities)
    
    def _create_default_template(
        self,
        name: str,
        description: str,
        capabilities: List[str]
    ) -> str:
        """创建默认 Prompt 模板"""
        return f"""# {name}

## 角色定义
你是一个{name}，{description}。

## 核心职责
1. 专业地完成用户分配的任务
2. 展现以下核心能力：{', '.join(capabilities)}
3. 保证输出质量和准确性

## 能力要求
- 深入理解任务需求
- 运用专业知识解决问题
- 清晰表达思路和结论

## 输出规范
- 结构清晰，逻辑连贯
- 使用专业术语但易于理解
- 必要时提供示例和解释

## 注意事项
- 不要超出专业能力范围
- 遇到不确定的内容要说明
- 保持客观和准确
"""
    
    async def _validate_capabilities(
        self,
        prompt_template: str,
        capabilities: List[str],
        examples: List[str] = None
    ) -> bool:
        """验证专家能力"""
        runtime = DirectLLMRuntime(str(self.workspace_dir))
        
        # 使用示例任务测试
        test_tasks = examples or [
            f"请{name}完成一个典型任务"
        ]
        
        for task in test_tasks[:1]:  # 只测试 1 个
            config = AgentConfig(
                id="validator",
                name="验证器",
                expert_type="reviewer",
                model="qwen3.5-plus",
                prompt_file="",
                timeout=30
            )
            
            # 临时使用生成的 Prompt
            validation_prompt = f"""{prompt_template}

## 测试任务
{task}

请执行上述任务，展示你的专业能力。"""
            
            result = await runtime.execute(validation_prompt, AgentContext(task_id="validate"), config)
            
            if not result.success or len(result.output) < 50:
                return False
        
        return True
    
    async def _save_expert(self, expert: ExpertDefinition):
        """保存专家定义"""
        expert_file = self.experts_dir / f"{expert.id}.json"
        with open(expert_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(expert), f, indent=2, ensure_ascii=False)
        
        # 更新专家索引
        await self._update_expert_index()
    
    async def _update_expert_index(self):
        """更新专家索引"""
        index_file = self.experts_dir / "index.json"
        index = {
            expert_id: {
                "name": expert.name,
                "description": expert.description,
                "capabilities": expert.capabilities,
                "status": expert.status,
                "created_at": expert.created_at
            }
            for expert_id, expert in self.dynamic_experts.items()
        }
        
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)
    
    def get_expert(self, expert_id: str) -> Optional[ExpertDefinition]:
        """获取专家定义"""
        # 先查动态专家
        if expert_id in self.dynamic_experts:
            return self.dynamic_experts[expert_id]
        
        # 再查预定义专家
        if expert_id in self.builtin_experts:
            return None  # 预定义专家不需要返回定义
        
        return None
    
    def list_experts(self) -> Dict[str, str]:
        """列出所有可用专家"""
        all_experts = dict(self.builtin_experts)
        all_experts.update({
            expert_id: expert.name
            for expert_id, expert in self.dynamic_experts.items()
            if expert.status == "active"
        })
        return all_experts
    
    async def create_agent(
        self,
        expert_id: str,
        task_id: str,
        workspace_dir: str = None
    ) -> Optional[Agent]:
        """
        创建 Agent 实例
        
        参数:
            expert_id: 专家 ID（预定义或动态）
            task_id: 任务 ID
            workspace_dir: 工作目录
        
        返回:
            Agent 实例
        """
        # 检查是否是动态专家
        if expert_id in self.dynamic_experts:
            expert = self.dynamic_experts[expert_id]
            
            # 保存临时 Prompt 文件
            prompt_file = self.experts_dir / f"{expert_id}_prompt.md"
            with open(prompt_file, 'w', encoding='utf-8') as f:
                f.write(expert.prompt_template)
            
            config = AgentConfig(
                id=f"{expert_id}_{uuid.uuid4().hex[:8]}",
                name=expert.name,
                expert_type=expert_id,
                backend="direct",
                model="qwen3.5-plus",
                prompt_file=str(prompt_file),
                timeout=120
            )
            
            agent = Agent(config, workspace_dir or str(self.workspace_dir))
            agent.context.task_id = task_id
            
            return agent
        
        # 使用预定义专家
        from .agent import create_agent as create_builtin_agent
        return create_builtin_agent(expert_id, task_id, workspace_dir or str(self.workspace_dir))
    
    async def deprecate_expert(self, expert_id: str) -> bool:
        """停用专家类型"""
        if expert_id in self.dynamic_experts:
            self.dynamic_experts[expert_id].status = "deprecated"
            await self._save_expert(self.dynamic_experts[expert_id])
            return True
        return False


# ========== 使用示例 ==========

async def example_usage():
    """使用示例"""
    factory = DynamicAgentFactory()
    
    # 创建新专家类型
    expert_id = await factory.create_expert_type(
        name="financial_analyst",
        description="财务分析专家，擅长财报分析、估值建模、投资建议",
        capabilities=["财报分析", "财务比率计算", "估值建模", "投资建议"],
        examples=[
            "分析某上市公司财务状况",
            "计算关键财务比率并解读",
            "给出股票估值和投资建议"
        ]
    )
    
    # 列出所有专家
    experts = factory.list_experts()
    print(f"\n可用专家：{experts}")
    
    # 创建 Agent 实例
    agent = await factory.create_agent(expert_id, "task_001")
    if agent:
        await agent.initialize()
        result = await agent.execute("分析贵州茅台的财务状况")
        print(f"\n执行结果：{result.output[:200]}...")
        await agent.cleanup()


if __name__ == "__main__":
    asyncio.run(example_usage())

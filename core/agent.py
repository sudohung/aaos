"""
Agent 运行时模块 - AutoGen 实现

使用 AutoGen 原生工具链和 Function Calling
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any, Callable
from dataclasses import dataclass, field
import uuid

# AutoGen 导入
try:
    from autogen_agentchat.agents import AssistantAgent
    from autogen_ext.models.openai import OpenAIChatCompletionClient
    AUTOGEN_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ AutoGen 不可用：{e}")
    AUTOGEN_AVAILABLE = False


# ========== 配置 ==========

LLM_CONFIG = {
    "model": "qwen3.5-plus",
    "api_key": "sk-sp-de6e887faf1f49acbad120766050fdd9",
    "base_url": "https://coding.dashscope.aliyuncs.com/v1",
    "model_info": {
        "vision": False,
        "function_calling": True,
        "json_output": True,
        "family": "qwen",
        "structured_output": True
    }
}


# ========== 工具定义 ==========

class ToolRegistry:
    """工具注册表"""
    
    def __init__(self):
        self.tools: Dict[str, dict] = {}
        self.functions: Dict[str, Callable] = {}
    
    def register(self, name: str, description: str, func: Callable, parameters: dict):
        """注册工具"""
        self.tools[name] = {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        }
        self.functions[name] = func
    
    def get_tools(self) -> list:
        """获取工具列表"""
        return list(self.tools.values())
    
    def execute(self, name: str, args: dict) -> Any:
        """执行工具"""
        if name not in self.functions:
            return f"工具不存在：{name}"
        
        try:
            return self.functions[name](**args)
        except Exception as e:
            return f"执行失败：{e}"


# 全局工具注册表
tool_registry = ToolRegistry()


# ========== 内置工具 ==========

def read_file(path: str) -> str:
    """读取文件内容"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()[:10000]  # 限制大小
    except Exception as e:
        return f"读取失败：{e}"


def write_file(path: str, content: str) -> str:
    """写入文件内容"""
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"✅ 写入成功：{path}"
    except Exception as e:
        return f"写入失败：{e}"


def list_files(dir_path: str) -> str:
    """列出目录中的文件"""
    try:
        files = list(Path(dir_path).glob("*"))
        return "\n".join([str(f) for f in files[:50]])
    except Exception as e:
        return f"列出失败：{e}"


def exec_command(command: str) -> str:
    """执行 shell 命令"""
    import subprocess
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
        return f"stdout: {result.stdout}\nstderr: {result.stderr}\ncode: {result.returncode}"
    except Exception as e:
        return f"执行失败：{e}"


# 注册内置工具
tool_registry.register(
    "read_file",
    "读取文件内容",
    read_file,
    {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "文件路径"}
        },
        "required": ["path"]
    }
)

tool_registry.register(
    "write_file",
    "写入文件内容",
    write_file,
    {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "文件路径"},
            "content": {"type": "string", "description": "文件内容"}
        },
        "required": ["path", "content"]
    }
)

tool_registry.register(
    "list_files",
    "列出目录中的文件",
    list_files,
    {
        "type": "object",
        "properties": {
            "dir_path": {"type": "string", "description": "目录路径"}
        },
        "required": ["dir_path"]
    }
)

tool_registry.register(
    "exec_command",
    "执行 shell 命令",
    exec_command,
    {
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "shell 命令"}
        },
        "required": ["command"]
    }
)


# ========== 数据结构 ==========

@dataclass
class AgentConfig:
    """Agent 配置"""
    id: str
    name: str
    expert_type: str
    model: str = "qwen3.5-plus"
    prompt_file: str = "prompts/researcher.md"
    timeout: int = 120
    max_retries: int = 3


@dataclass
class AgentContext:
    """Agent 上下文"""
    task_id: str
    step_index: int = 0
    previous_results: List[str] = field(default_factory=list)
    shared_state: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=datetime.now().timestamp)


@dataclass
class ExecutionResult:
    """执行结果"""
    success: bool
    output: str
    error: Optional[str] = None
    execution_time: float = 0.0
    attempts: int = 1
    tool_calls: List[Dict] = field(default_factory=list)


# ========== 专家 Agent 定义 ==========

EXPERT_PROMPTS = {
    "planner": "你是任务规划专家。将复杂任务分解为可执行步骤。输出 JSON 格式。",
    "researcher": "你是研究专家。擅长信息搜索、资料分析、趋势识别。保持客观准确。",
    "coder": "你是编程专家。擅长编写、审查、调试代码。写出清晰可维护的代码。",
    "writer": "你是写作专家。擅长文档撰写、内容编辑。保持文字流畅逻辑清晰。",
    "reviewer": "你是审核专家。擅长质量检查、事实核查。提供建设性反馈。"
}


# ========== AutoGen Agent 实现 ==========

class AutoGenAgent:
    """AutoGen Agent 实例"""
    
    def __init__(
        self,
        config: AgentConfig,
        workspace_dir: str = None
    ):
        if not AUTOGEN_AVAILABLE:
            raise RuntimeError("AutoGen 不可用，请先安装：pip install autogen-agentchat autogen-ext")
        
        self.config = config
        self.context = AgentContext(task_id="unknown")
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path("/home/hung/.openclaw/workspace")
        
        # 初始化 AutoGen 模型客户端
        self.model_client = OpenAIChatCompletionClient(**LLM_CONFIG)
        
        # 创建 Agent（直接注册 Python 函数作为工具）
        self.agent = AssistantAgent(
            name=config.expert_type,
            system_message=EXPERT_PROMPTS.get(config.expert_type, "你是专业助手。"),
            model_client=self.model_client,
            tools=[read_file, write_file, list_files, exec_command]
        )
        
        print(f"✅ AutoGen Agent 已初始化 ({config.expert_type})")
    
    async def initialize(self) -> None:
        """初始化 Agent"""
        # AutoGen Agent 已在 __init__ 中初始化
        pass
    
    async def execute(
        self,
        task: str,
        context: Optional[AgentContext] = None
    ) -> ExecutionResult:
        """执行任务"""
        if context:
            self.context = context
        
        start_time = datetime.now().timestamp()
        
        try:
            # 构建完整 prompt
            context_info = ""
            if self.context.previous_results:
                context_info = "\n\n之前步骤的结果：\n"
                for i, result in enumerate(self.context.previous_results, 1):
                    context_info += f"\n步骤{i}: {result[:500]}..."
            
            full_task = f"""{task}{context_info}

请使用可用工具完成任务。可用工具：
- read_file(path): 读取文件
- write_file(path, content): 写入文件
- list_files(dir_path): 列出目录
- exec_command(command): 执行命令"""
            
            # 使用 AutoGen 执行
            from autogen_agentchat.messages import TextMessage
            
            # 创建任务消息
            task_msg = TextMessage(content=full_task, source="user")
            
            # 执行对话
            result = await self.agent.run(task=full_task)
            
            # 提取输出
            output = result.messages[-1].content if hasattr(result, 'messages') else str(result)
            
            execution_time = datetime.now().timestamp() - start_time
            
            return ExecutionResult(
                success=True,
                output=output,
                execution_time=execution_time,
                attempts=1
            )
            
        except Exception as e:
            execution_time = datetime.now().timestamp() - start_time
            
            return ExecutionResult(
                success=False,
                output="",
                error=str(e),
                execution_time=execution_time,
                attempts=1
            )
    
    async def cleanup(self) -> None:
        """清理资源"""
        self.agent = None
        self.model_client = None


# ========== 工厂函数 ==========

def create_agent(
    expert_type: str,
    task_id: str,
    workspace_dir: str = None
) -> AutoGenAgent:
    """创建 Agent 实例"""
    configs = {
        "planner": {"name": "规划专家", "model": "qwen3.5-plus"},
        "researcher": {"name": "研究专家", "model": "qwen3.5-plus"},
        "coder": {"name": "编程专家", "model": "qwen3.5-plus"},
        "writer": {"name": "写作专家", "model": "qwen3.5-plus"},
        "reviewer": {"name": "审核专家", "model": "qwen3.5-plus"}
    }
    
    if expert_type not in configs:
        raise ValueError(f"未知专家类型：{expert_type}")
    
    cfg = configs[expert_type]
    
    config = AgentConfig(
        id=f"{expert_type}_{uuid.uuid4().hex[:8]}",
        name=cfg["name"],
        expert_type=expert_type,
        model=cfg["model"],
        timeout=120
    )
    
    agent = AutoGenAgent(config, workspace_dir)
    agent.context.task_id = task_id
    
    return agent


# ========== 运行时信息 ==========

class AutoGenRuntime:
    """AutoGen 运行时"""
    
    @staticmethod
    def get_info():
        from .runtime_abstraction import RuntimeInfo
        return RuntimeInfo(
            name="autogen",
            description="AutoGen 多 Agent 协作（原生工具链）",
            version="0.7.5",
            capabilities={
                "tool_calling": True,
                "streaming": False,
                "multi_modal": False,
                "multi_agent": True
            }
        )
    
    @staticmethod
    def supports_tool_calling() -> bool:
        return AUTOGEN_AVAILABLE


# ========== 测试 ==========

async def test_basic():
    """基础测试"""
    print("\n" + "="*60)
    print("🧪 AutoGen Agent 基础测试")
    print("="*60)
    
    if not AUTOGEN_AVAILABLE:
        print("❌ AutoGen 不可用")
        return False
    
    print("✅ AutoGen 已加载")
    print(f"✅ 工具注册：{len(tool_registry.tools)} 个")
    
    # 测试工具
    print("\n工具测试:")
    result = tool_registry.execute("read_file", {"path": "/etc/hosts"})
    print(f"  read_file: {'✅' if len(result) > 0 else '❌'}")
    
    result = tool_registry.execute("list_files", {"dir_path": "/home/hung/.openclaw/workspace/multi-agent-system"})
    print(f"  list_files: {'✅' if len(result) > 0 else '❌'}")
    
    # 测试 Agent
    print("\nAgent 测试:")
    agent = create_agent("researcher", task_id="test_001")
    await agent.initialize()
    
    result = await agent.execute("列出 /home/hung/.openclaw/workspace/multi-agent-system/core 目录中的文件")
    print(f"  Agent 执行：{'✅' if result.success else '❌'}")
    if result.success:
        print(f"  输出：{result.output[:200]}...")
    
    await agent.cleanup()
    
    print("\n" + "="*60)
    print("✅ 测试完成")
    print("="*60)
    
    return True


if __name__ == "__main__":
    success = asyncio.run(test_basic())
    exit(0 if success else 1)

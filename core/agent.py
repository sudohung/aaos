"""
Agent 运行时模块 - Direct LLM API 实现

直接调用阿里云百炼 (DashScope) API
"""

import asyncio
import json
import httpx
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field
import yaml
import uuid


@dataclass
class AgentConfig:
    """Agent 配置"""
    id: str
    name: str
    expert_type: str
    backend: str = "direct"
    model: str = "qwen3.5-plus"
    prompt_file: str = "prompts/researcher.md"
    timeout: int = 120
    max_retries: int = 3
    api_key: str = ""
    base_url: str = ""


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


class DirectLLMRuntime:
    """Direct LLM API 实现（支持工具调用）"""
    
    # ========== 工具定义 ==========
    TOOLS = [
        {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "读取文件内容",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "文件路径"}
                    },
                    "required": ["path"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "write_file",
                "description": "写入文件内容",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "文件路径"},
                        "content": {"type": "string", "description": "文件内容"}
                    },
                    "required": ["path", "content"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "list_files",
                "description": "列出目录中的文件",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "dir_path": {"type": "string", "description": "目录路径"}
                    },
                    "required": ["dir_path"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "exec_command",
                "description": "执行 shell 命令",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string", "description": "shell 命令"}
                    },
                    "required": ["command"]
                }
            }
        }
    ]
    
    @staticmethod
    def get_info():
        """获取运行时信息"""
        from .runtime_abstraction import RuntimeInfo
        return RuntimeInfo(
            name="direct",
            description="直接调用 LLM API（支持工具调用）",
            version="1.1.0",
            capabilities={
                "tool_calling": True,
                "streaming": True,
                "multi_modal": False
            }
        )
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or "/home/hung/.openclaw/workspace"
        self.config = self._load_llm_config()
        # 存储 API 配置作为实例变量
        self.api_key = self.config["llm"]["dashscope"]["api_key"]
        self.base_url = self.config["llm"]["dashscope"]["base_url"]
        # 使用 Limits 配置连接池，禁用 HTTP/2 避免兼容性问题
        limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=10.0), limits=limits, http2=False)
    
    def _load_llm_config(self) -> Dict:
        """加载 LLM 配置"""
        config_file = Path(self.workspace_dir) / "multi-agent-system" / "config" / "llm.yaml"
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            except Exception as e:
                print(f"⚠️ 加载配置文件失败：{e}，使用默认配置")
        
        # 默认配置
        return {
            "llm": {
                "dashscope": {
                    "base_url": "https://coding.dashscope.aliyuncs.com/v1",
                    "api_key": "sk-sp-de6e887faf1f49acbad120766050fdd9",
                    "models": {
                        "qwen3.5-plus": "qwen3.5-plus"
                    }
                }
            }
        }
    
    async def initialize(self, config: AgentConfig) -> None:
        """初始化运行时"""
        # 从配置文件加载 API Key
        if not config.api_key:
            config.api_key = self.config["llm"]["dashscope"]["api_key"]
        if not config.base_url:
            config.base_url = self.config["llm"]["dashscope"]["base_url"]
        
        print(f"✅ DirectLLM 已初始化 ({config.model})")
    
    async def execute(
        self,
        task: str,
        context: AgentContext = None,
        config: Any = None
    ) -> ExecutionResult:
        """使用 Direct LLM API 执行任务"""
        print(f"[DEBUG] execute 开始：task={task[:50]}...")
        
        # 确保 API 配置已加载（支持 AgentConfig 或 dict）
        if config:
            if hasattr(config, 'api_key'):
                api_key = getattr(config, 'api_key', self.api_key)
                base_url = getattr(config, 'base_url', self.base_url)
            else:
                api_key = config.get("api_key", self.api_key)
                base_url = config.get("base_url", self.base_url)
        else:
            api_key = self.api_key
            base_url = self.base_url
        
        if not api_key:
            api_key = self.config["llm"]["dashscope"]["api_key"]
        if not base_url:
            base_url = self.config["llm"]["dashscope"]["base_url"]
        
        print(f"[DEBUG] API 配置：base_url={base_url}")
        
        start_time = datetime.now().timestamp()
        attempt = 0
        # 支持 AgentConfig 或 dict
        if config:
            max_retries = getattr(config, 'max_retries', 3) if hasattr(config, 'max_retries') else config.get("max_retries", 3)
        else:
            max_retries = 3
        last_error = None
        
        while attempt < max_retries:
            try:
                print(f"[DEBUG] 尝试 {attempt + 1}/{max_retries}")
                print(f"[DEBUG] 构建 prompt...")
                prompt = await self._build_prompt(task, context, base_url, api_key)
                print(f"[DEBUG] prompt 长度：{len(prompt)}")
                print(f"[DEBUG] 调用 LLM...")
                result = await self._call_llm(prompt, base_url, api_key)
                print(f"[DEBUG] LLM 返回长度：{len(result)}")
                
                execution_time = datetime.now().timestamp() - start_time
                
                return ExecutionResult(
                    success=True,
                    output=result,
                    execution_time=execution_time,
                    attempts=attempt + 1
                )
                
            except Exception as e:
                last_error = str(e)
                attempt += 1
                print(f"⚠️ 尝试 {attempt}/{max_retries}: {last_error}")
                
                if attempt < max_retries:
                    await asyncio.sleep(2 ** attempt)
        
        execution_time = datetime.now().timestamp() - start_time
        
        return ExecutionResult(
            success=False,
            output="",
            error=last_error,
            execution_time=execution_time,
            attempts=attempt
        )
    
    async def _build_prompt(
        self,
        task: str,
        context: AgentContext,
        base_url: str = None,
        api_key: str = None
    ) -> str:
        """构建完整的 Prompt"""
        # 使用默认 prompt
        system_prompt = f"你是一个专业助手，请专业地完成以下任务。"
        
        context_info = ""
        if context.previous_results:
            context_info = "\n\n之前步骤的结果：\n"
            for i, result in enumerate(context.previous_results, 1):
                context_info += f"\n步骤{i}: {result[:500]}..."
        
        full_prompt = f"""{system_prompt}

## 当前任务
{task}
{context_info}

请输出完整的执行结果："""
        
        return full_prompt
    
    async def _call_llm(self, prompt: str, base_url: str = None, api_key: str = None) -> str:
        """调用 LLM API (异步版本)"""
        # 使用传入的值，如果为空则使用实例变量
        api_key = api_key or self.api_key
        base_url = base_url or self.base_url
        
        messages = [
            {"role": "user", "content": prompt}
        ]
        
        payload = {
            "model": "qwen3.5-plus",
            "messages": messages,
            "max_tokens": 8192,
            "temperature": 0.7,
            "tools": self.TOOLS,
            "tool_choice": "auto"
        }
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        url = f"{base_url}/chat/completions"
        
        # 使用 httpx 异步客户端 (禁用 HTTP/2 避免兼容性问题)
        async with httpx.AsyncClient(timeout=120.0, http2=False) as client:
            response = await client.post(
                url,
                headers=headers,
                json=payload
            )
        
        if response.status_code != 200:
            raise RuntimeError(f"API 请求失败：{response.status_code} - {response.text[:500]}")
        
        data = response.json()
        message = data["choices"][0]["message"]
        
        # 检查是否有工具调用
        if "tool_calls" in message and message["tool_calls"]:
            tool_calls = message["tool_calls"]
            tool_results = []
            
            for tool_call in tool_calls:
                func = tool_call["function"]
                name = func["name"]
                args = json.loads(func["arguments"])
                
                print(f"🔧 调用工具：{name}({args})")
                result = self.execute_tool(name, args)
                tool_results.append({
                    "tool_call_id": tool_call["id"],
                    "name": name,
                    "result": result
                })
                print(f"✅ 工具返回：{result[:100]}...")
            
            # 如果有工具调用，进行第二轮对话获取最终结果
            messages.append(message)
            for tr in tool_results:
                messages.append({
                    "role": "tool",
                    "tool_call_id": tr["tool_call_id"],
                    "content": tr["result"]
                })
            
            # 第二轮调用
            payload["messages"] = messages
            async with httpx.AsyncClient(timeout=120.0, http2=False) as client:
                response = await client.post(url, headers=headers, json=payload)
            
            data = response.json()
            output = data["choices"][0]["message"]["content"]
            print(f"✅ 工具调用完成，最终输出长度：{len(output)}")
            return output
        else:
            output = message["content"]
            print(f"✅ LLM 调用成功，输出长度：{len(output)}")
            return output
    
    async def cleanup(self) -> None:
        """清理资源"""
        await self.client.aclose()
    
    async def initialize(self, config: Any) -> None:
        """初始化运行时"""
        # 支持 AgentConfig 对象或 dict
        if hasattr(config, 'api_key'):
            self.api_key = getattr(config, 'api_key', self.api_key)
            self.base_url = getattr(config, 'base_url', self.base_url)
        elif isinstance(config, dict):
            self.api_key = config.get("api_key", self.api_key)
            self.base_url = config.get("base_url", self.base_url)
    
    def supports_tool_calling(self) -> bool:
        """是否支持工具调用"""
        return True
    
    def execute_tool(self, name: str, args: dict) -> str:
        """执行工具"""
        import subprocess
        
        try:
            if name == "read_file":
                path = args.get("path")
                with open(path, 'r', encoding='utf-8') as f:
                    return f.read()[:10000]  # 限制大小
            
            elif name == "write_file":
                path = args.get("path")
                content = args.get("content")
                Path(path).parent.mkdir(parents=True, exist_ok=True)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return f"✅ 写入成功：{path}"
            
            elif name == "list_files":
                dir_path = args.get("dir_path")
                files = list(Path(dir_path).glob("*"))
                return "\n".join([str(f) for f in files[:50]])
            
            elif name == "exec_command":
                command = args.get("command")
                result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
                return f"stdout: {result.stdout}\nstderr: {result.stderr}\ncode: {result.returncode}"
            
            else:
                return f"❌ 未知工具：{name}"
                
        except Exception as e:
            return f"❌ 执行失败：{e}"


class Agent:
    """Agent 实例"""
    
    def __init__(
        self,
        config: AgentConfig,
        workspace_dir: str = None
    ):
        self.config = config
        self.context = AgentContext(task_id="unknown")
        self.workspace_dir = workspace_dir or "/home/hung/.openclaw/workspace"
        self.runtime = DirectLLMRuntime(self.workspace_dir)
    
    async def initialize(self) -> None:
        """初始化 Agent"""
        await self.runtime.initialize(self.config)
    
    async def execute(
        self,
        task: str,
        context: Optional[AgentContext] = None
    ) -> ExecutionResult:
        """执行任务"""
        if context:
            self.context = context
        
        return await self.runtime.execute(task, self.context, self.config)
    
    async def cleanup(self) -> None:
        """清理资源"""
        await self.runtime.cleanup()


def create_agent(
    expert_type: str,
    task_id: str,
    workspace_dir: str = None
) -> Agent:
    """创建 Agent 实例"""
    configs = {
        "planner": {
            "name": "规划专家",
            "model": "qwen3.5-plus",
            "prompt_file": "prompts/planner.md"
        },
        "researcher": {
            "name": "研究专家",
            "model": "qwen3.5-plus",
            "prompt_file": "prompts/researcher.md"
        },
        "coder": {
            "name": "编程专家",
            "model": "qwen3.5-plus",
            "prompt_file": "prompts/coder.md"
        },
        "writer": {
            "name": "写作专家",
            "model": "qwen3.5-plus",
            "prompt_file": "prompts/writer.md"
        },
        "reviewer": {
            "name": "审核专家",
            "model": "qwen3.5-plus",
            "prompt_file": "prompts/reviewer.md"
        }
    }
    
    if expert_type not in configs:
        raise ValueError(f"未知专家类型：{expert_type}")
    
    cfg = configs[expert_type]
    
    config = AgentConfig(
        id=f"{expert_type}_{uuid.uuid4().hex[:8]}",
        name=cfg["name"],
        expert_type=expert_type,
        backend="direct",
        model=cfg["model"],
        prompt_file=cfg["prompt_file"],
        timeout=120
    )
    
    agent = Agent(config, workspace_dir)
    agent.context.task_id = task_id
    
    return agent


async def example_usage():
    """使用示例"""
    agent = create_agent("researcher", task_id="task_001")
    await agent.initialize()
    result = await agent.execute("研究 2026 年 AI 行业发展趋势")
    
    if result.success:
        print(f"✅ 任务完成")
        print(f"输出：{result.output[:500]}...")
        print(f"执行时间：{result.execution_time:.2f}秒")
    else:
        print(f"❌ 任务失败：{result.error}")
    
    await agent.cleanup()


if __name__ == "__main__":
    asyncio.run(example_usage())

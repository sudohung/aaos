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


class DirectLLMRuntime:
    """Direct LLM API 实现"""
    
    @staticmethod
    def get_info():
        """获取运行时信息"""
        from .runtime_abstraction import RuntimeInfo
        return RuntimeInfo(
            name="direct",
            description="直接调用 LLM API",
            version="1.0.0",
            capabilities={
                "tool_calling": False,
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
    
    async def initialize(self, config: Dict[str, Any]) -> None:
        """初始化运行时"""
        if config:
            self.api_key = config.get("api_key", self.api_key)
            self.base_url = config.get("base_url", self.base_url)
    
    async def execute(
        self,
        task: str,
        context: AgentContext = None,
        config: Dict[str, Any] = None
    ) -> ExecutionResult:
        """使用 Direct LLM API 执行任务"""
        # 确保 API 配置已加载
        api_key = config.get("api_key", self.api_key) if config else self.api_key
        base_url = config.get("base_url", self.base_url) if config else self.base_url
        
        if not api_key:
            api_key = self.config["llm"]["dashscope"]["api_key"]
        if not base_url:
            base_url = self.config["llm"]["dashscope"]["base_url"]
        
        start_time = datetime.now().timestamp()
        attempt = 0
        max_retries = config.get("max_retries", 3) if config else 3
        last_error = None
        
        while attempt < max_retries:
            try:
                prompt = await self._build_prompt(task, context)
                result = await self._call_llm(prompt, base_url, api_key)
                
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
    
    async def _build_prompt(self, task: str, context: AgentContext = None) -> str:
        """构建完整的 Prompt"""
        system_prompt = "你是一个专业助手，请专业地完成以下任务。"
        
        context_info = ""
        if context and hasattr(context, 'previous_results') and context.previous_results:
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
            "temperature": 0.7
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
        output = data["choices"][0]["message"]["content"]
        
        return output
    
    async def cleanup(self) -> None:
        """清理资源"""
        await self.client.aclose()
    
    def supports_tool_calling(self) -> bool:
        """是否支持工具调用"""
        return False


# ========== AutoGenAgent 类 (Orchestrator 需要) ==========

class AutoGenAgent:
    """AutoGen 风格 Agent (兼容 Orchestrator)"""
    
    def __init__(self, expert_type: str = "researcher", task_id: str = None, workspace_dir: str = None):
        self.expert_type = expert_type
        self.task_id = task_id
        self.workspace_dir = workspace_dir or "/home/hung/.openclaw/workspace"
        self.client = None
        self.api_key = "sk-sp-de6e887faf1f49acbad120766050fdd9"
        self.base_url = "https://coding.dashscope.aliyuncs.com/v1"
        self.model = "qwen3.5-plus"
        
        self.prompts = {
            "planner": "你是一个任务规划专家。请将任务分解为可执行的步骤。输出 JSON 格式。",
            "researcher": "你是一个研究专家。请提供专业的研究分析。",
            "coder": "你是一个编程专家。请编写高质量的代码。",
            "writer": "你是一个写作专家。请撰写清晰的文章。",
            "reviewer": "你是一个审核专家。请提供质量审核和反馈。"
        }
    
    async def initialize(self, config: Dict[str, Any] = None) -> None:
        """初始化 Agent"""
        self.client = httpx.AsyncClient(timeout=120.0, http2=False)
        if config:
            self.api_key = config.get("api_key", self.api_key)
            self.base_url = config.get("base_url", self.base_url)
            self.model = config.get("model", self.model)
    
    async def execute(self, task: str, context: AgentContext = None, config: Dict[str, Any] = None) -> ExecutionResult:
        """执行任务"""
        start_time = datetime.now().timestamp()
        max_retries = config.get("max_retries", 3) if config else 3
        timeout = config.get("timeout", 120) if config else 120
        
        system_prompt = self.prompts.get(self.expert_type, "你是一个专业助手。")
        
        # 构建上下文信息
        context_info = ""
        if context and context.previous_results:
            context_info = "\n\n之前步骤的结果：\n"
            for i, result in enumerate(context.previous_results, 1):
                context_info += f"\n步骤{i}: {result[:500]}..."
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"{task}{context_info}"}
        ]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": 8192,
            "temperature": 0.7
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        last_error = None
        
        for attempt in range(max_retries):
            try:
                response = await self.client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=timeout
                )
                
                if response.status_code == 200:
                    data = response.json()
                    execution_time = datetime.now().timestamp() - start_time
                    return ExecutionResult(
                        success=True,
                        output=data["choices"][0]["message"]["content"],
                        execution_time=execution_time,
                        attempts=attempt + 1
                    )
                else:
                    raise RuntimeError(f"API 错误 {response.status_code}")
                    
            except Exception as e:
                last_error = str(e)
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
        
        execution_time = datetime.now().timestamp() - start_time
        return ExecutionResult(
            success=False,
            output="",
            error=last_error,
            execution_time=execution_time,
            attempts=max_retries
        )
    
    async def cleanup(self) -> None:
        """清理资源"""
        if self.client:
            await self.client.aclose()


# ========== 便捷函数 ==========

def create_agent(
    expert_type: str,
    task_id: str,
    workspace_dir: str = None
) -> AutoGenAgent:
    """创建 Agent 实例"""
    return AutoGenAgent(expert_type, task_id, workspace_dir)


class SimpleAgent:
    """简化版 Agent（用于 main.py）"""
    
    def __init__(self, expert_type: str = "researcher", task_id: str = None, workspace_dir: str = None):
        self.expert_type = expert_type
        self.task_id = task_id
        self.workspace_dir = workspace_dir or "/home/hung/.openclaw/workspace"
        self.client = httpx.Client(timeout=60.0)
        
        self.api_key = "sk-sp-de6e887faf1f49acbad120766050fdd9"
        self.base_url = "https://coding.dashscope.aliyuncs.com/v1"
        self.model = "qwen3.5-plus"
        
        self.prompts = {
            "planner": "你是一个任务规划专家。请将任务分解为可执行的步骤。输出 JSON 格式。",
            "researcher": "你是一个研究专家。请提供专业的研究分析。",
            "coder": "你是一个编程专家。请编写高质量的代码。",
            "writer": "你是一个写作专家。请撰写清晰的文章。",
            "reviewer": "你是一个审核专家。请提供质量审核和反馈。"
        }
    
    def execute(self, task: str, timeout: int = 120, max_retries: int = 3) -> str:
        """执行任务（使用 httpx 同步模式，带重试）"""
        system_prompt = self.prompts.get(self.expert_type, "你是一个专业助手。")
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": task}
            ],
            "max_tokens": 4096,
            "temperature": 0.7
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        last_error = None
        
        for attempt in range(max_retries):
            try:
                response = self.client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=timeout
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
                else:
                    raise RuntimeError(f"API 错误 {response.status_code}")
                    
            except Exception as e:
                last_error = str(e)
                if attempt < max_retries - 1:
                    import time
                    time.sleep(2 ** attempt)
        
        raise RuntimeError(f"API 调用失败 ({max_retries}次尝试): {last_error}")


if __name__ == "__main__":
    async def test():
        runtime = DirectLLMRuntime()
        await runtime.initialize({})
        
        result = await runtime.execute(
            task="用 10 个字回答你好",
            context=None,
            config={}
        )
        
        print(f"结果：{result.output[:100] if result.success else result.error}")
    
    asyncio.run(test())

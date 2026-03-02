"""
Agent 运行时抽象层

支持多种运行时实现，可动态切换
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, Type
from dataclasses import dataclass
import importlib


@dataclass
class RuntimeInfo:
    """运行时信息"""
    name: str
    description: str
    version: str
    capabilities: Dict[str, bool]


# ========== 运行时抽象基类 ==========

class AgentRuntime(ABC):
    """Agent 运行时抽象基类"""
    
    @staticmethod
    @abstractmethod
    def get_info() -> RuntimeInfo:
        """获取运行时信息"""
        pass
    
    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> None:
        """初始化运行时"""
        pass
    
    @abstractmethod
    async def execute(
        self,
        task: str,
        context: Dict[str, Any],
        config: Dict[str, Any]
    ) -> str:
        """执行任务"""
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """清理资源"""
        pass
    
    @abstractmethod
    def supports_tool_calling(self) -> bool:
        """是否支持工具调用"""
        pass


# ========== 运行时注册表 ==========

class RuntimeRegistry:
    """运行时注册表"""
    
    _runtimes: Dict[str, Type[AgentRuntime]] = {}
    
    @classmethod
    def register(cls, name: str):
        """注册运行时"""
        def decorator(runtime_class: Type[AgentRuntime]):
            cls._runtimes[name] = runtime_class
            return runtime_class
        return decorator
    
    @classmethod
    def get(cls, name: str) -> Optional[Type[AgentRuntime]]:
        """获取运行时类"""
        return cls._runtimes.get(name)
    
    @classmethod
    def list_runtimes(cls) -> Dict[str, RuntimeInfo]:
        """列出所有可用运行时"""
        return {
            name: runtime_class.get_info()
            for name, runtime_class in cls._runtimes.items()
        }
    
    @classmethod
    def create(cls, name: str, **kwargs) -> AgentRuntime:
        """创建运行时实例"""
        runtime_class = cls.get(name)
        if not runtime_class:
            raise ValueError(f"未知运行时：{name}")
        return runtime_class(**kwargs)


# ========== 运行时管理器 ==========

class RuntimeManager:
    """运行时管理器"""
    
    def __init__(self, default_runtime: str = "direct"):
        self.default_runtime = default_runtime
        self.current_runtime: Optional[AgentRuntime] = None
        self.runtime_configs: Dict[str, Dict] = {}
    
    def register_runtime(
        self,
        name: str,
        config: Dict[str, Any],
        runtime_class: Type[AgentRuntime]
    ):
        """注册运行时配置"""
        RuntimeRegistry.register(name)(runtime_class)
        self.runtime_configs[name] = config
    
    async def switch_runtime(self, runtime_name: str = None) -> AgentRuntime:
        """切换运行时"""
        name = runtime_name or self.default_runtime
        
        # 清理当前运行时
        if self.current_runtime:
            await self.current_runtime.cleanup()
        
        # 创建新运行时
        runtime_class = RuntimeRegistry.get(name)
        if not runtime_class:
            raise ValueError(f"未知运行时：{name}")
        
        self.current_runtime = runtime_class()
        config = self.runtime_configs.get(name, {})
        await self.current_runtime.initialize(config)
        
        print(f"🔄 已切换运行时：{name}")
        
        return self.current_runtime
    
    async def get_runtime(self) -> AgentRuntime:
        """获取当前运行时"""
        if not self.current_runtime:
            await self.switch_runtime()
        return self.current_runtime
    
    async def execute(
        self,
        task: str,
        context: Dict[str, Any] = None,
        config: Dict[str, Any] = None
    ) -> str:
        """使用当前运行时执行任务"""
        runtime = await self.get_runtime()
        return await runtime.execute(
            task=task,
            context=context or {},
            config=config or {}
        )
    
    def list_available_runtimes(self) -> Dict[str, RuntimeInfo]:
        """列出可用运行时"""
        return RuntimeRegistry.list_runtimes()


# ========== 运行时工厂 ==========

def create_runtime_manager(default_runtime: str = "direct") -> RuntimeManager:
    """创建运行时管理器"""
    manager = RuntimeManager(default_runtime)
    
    # 注册 Direct LLM 运行时
    from .agent import DirectLLMRuntime
    manager.register_runtime(
        "direct",
        {
            "api_key": "sk-sp-de6e887faf1f49acbad120766050fdd9",
            "base_url": "https://coding.dashscope.aliyuncs.com/v1",
            "model": "qwen3.5-plus"
        },
        DirectLLMRuntime
    )
    
    # 注册 AutoGen 运行时
    try:
        from .autogen_integration import AutoGenRuntime
        manager.register_runtime(
            "autogen",
            {
                "model": "qwen3.5-plus",
                "api_key": "sk-sp-de6e887faf1f49acbad120766050fdd9",
                "base_url": "https://coding.dashscope.aliyuncs.com/v1"
            },
            AutoGenRuntime
        )
    except ImportError:
        print("⚠️ AutoGen 运行时不可用")
    
    # 注册 OpenClaw 运行时
    try:
        from .openclaw_runtime import OpenClawRuntime
        manager.register_runtime(
            "openclaw",
            {
                "workspace": "/home/hung/.openclaw/workspace"
            },
            OpenClawRuntime
        )
    except ImportError:
        print("⚠️ OpenClaw 运行时不可用")
    
    return manager


# ========== 使用示例 ==========

async def example_usage():
    """使用示例"""
    print("\n" + "="*60)
    print("🧪 运行时切换示例")
    print("="*60)
    
    # 创建管理器
    manager = create_runtime_manager(default_runtime="direct")
    
    # 列出可用运行时
    print("\n可用运行时:")
    runtimes = manager.list_available_runtimes()
    for name, info in runtimes.items():
        print(f"  {name}: {info.description}")
    
    # 使用 Direct 运行时
    print("\n1. 使用 Direct 运行时")
    manager.switch_runtime("direct")
    result = await manager.execute("用 10 个字回答你好")
    print(f"结果：{result[:50]}")
    
    # 切换到 AutoGen 运行时
    print("\n2. 切换到 AutoGen 运行时")
    try:
        await manager.switch_runtime("autogen")
        result = await manager.execute("用 10 个字回答你好")
        print(f"结果：{result[:50]}")
    except Exception as e:
        print(f"AutoGen 不可用：{e}")
    
    print("\n" + "="*60)
    print("示例完成")
    print("="*60)


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())

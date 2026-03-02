# 运行时切换指南

**版本**: 1.0.0  
**日期**: 2026-03-02

---

## 📊 概述

系统支持多种 Agent 运行时实现，可动态切换：

| 运行时 | 状态 | 说明 |
|--------|------|------|
| **Direct** | ✅ 可用 | 直接调用 LLM API |
| **AutoGen** | ⚠️ 开发中 | AutoGen 集成 |
| **OpenClaw** | ⚠️ 规划中 | OpenClaw 工具集成 |

---

## 🚀 快速开始

### 1. 创建运行时管理器

```python
from core.runtime_abstraction import create_runtime_manager

# 创建管理器（默认使用 Direct 运行时）
manager = create_runtime_manager(default_runtime="direct")
```

### 2. 列出可用运行时

```python
runtimes = manager.list_available_runtimes()

for name, info in runtimes.items():
    print(f"{name}: {info.description}")
```

输出：
```
direct: 直接调用 LLM API
autogen: AutoGen 多 Agent 协作 (如果可用)
openclaw: OpenClaw 工具集成 (如果可用)
```

### 3. 切换运行时

```python
# 切换到 Direct 运行时
await manager.switch_runtime("direct")

# 切换到 AutoGen 运行时
await manager.switch_runtime("autogen")
```

### 4. 执行任务

```python
# 使用当前运行时执行任务
result = await manager.execute(
    task="研究 AI 行业趋势",
    context={"task_id": "task_001"}
)
```

---

## 🔧 配置运行时

### 注册自定义运行时

```python
from core.runtime_abstraction import RuntimeRegistry, AgentRuntime

# 定义运行时类
class MyCustomRuntime(AgentRuntime):
    @staticmethod
    def get_info():
        return RuntimeInfo(
            name="my_custom",
            description="我的自定义运行时",
            version="1.0.0",
            capabilities={"tool_calling": True}
        )
    
    async def initialize(self, config):
        # 初始化逻辑
        pass
    
    async def execute(self, task, context, config):
        # 执行逻辑
        return "结果"
    
    async def cleanup(self):
        # 清理逻辑
        pass
    
    def supports_tool_calling(self) -> bool:
        return True

# 注册运行时
RuntimeRegistry.register("my_custom")(MyCustomRuntime)
```

### 配置运行时参数

```python
manager = create_runtime_manager()

# 注册运行时并配置
manager.register_runtime(
    name="direct",
    config={
        "api_key": "your-api-key",
        "base_url": "https://api.example.com/v1",
        "model": "qwen3.5-plus"
    },
    runtime_class=DirectLLMRuntime
)
```

---

## 📋 使用场景

### 场景 1: 简单任务使用 Direct

```python
manager = create_runtime_manager(default_runtime="direct")
result = await manager.execute("用 10 个字回答你好")
```

### 场景 2: 复杂任务使用 AutoGen

```python
manager = create_runtime_manager(default_runtime="autogen")
result = await manager.execute_group_chat(
    task="讨论 AI 的未来发展",
    expert_types=["researcher", "writer", "reviewer"]
)
```

### 场景 3: 需要工具调用

```python
# 检查运行时是否支持工具调用
runtime = await manager.get_runtime()

if runtime.supports_tool_calling():
    # 使用工具调用
    result = await manager.execute(
        task="读取文件并分析",
        config={"tools": ["read_file", "analyze"]}
    )
else:
    # 降级到简单执行
    result = await manager.execute("分析文件内容")
```

---

## 🎯 运行时对比

| 特性 | Direct | AutoGen | OpenClaw |
|------|--------|---------|----------|
| **工具调用** | ❌ | ✅ | ✅ |
| **多 Agent** | ❌ | ✅ | ✅ |
| **流式输出** | ✅ | ⚠️ | ✅ |
| **多模态** | ❌ | ⚠️ | ⚠️ |
| **性能** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| **复杂度** | ⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |

---

## ⚠️ 注意事项

### 1. 运行时切换成本

```python
# 每次切换都会清理当前运行时资源
await manager.switch_runtime("autogen")  # 会清理 Direct 运行时
```

### 2. 配置持久化

```python
# 运行时配置不会自动保存
# 需要在每次创建管理器时重新配置
manager = create_runtime_manager()
manager.register_runtime(...)  # 重新注册
```

### 3. 兼容性检查

```python
# 检查运行时是否支持某功能
runtime = await manager.get_runtime()

if not runtime.supports_tool_calling():
    print("当前运行时不支持工具调用")
```

---

## 🧪 测试

### 基础测试

```python
from core.runtime_abstraction import create_runtime_manager
import asyncio

async def test_runtime_switching():
    manager = create_runtime_manager()
    
    # 测试切换
    await manager.switch_runtime("direct")
    result = await manager.execute("测试")
    
    print("✅ 运行时切换测试通过")

asyncio.run(test_runtime_switching())
```

### 功能测试

```python
# 测试所有可用运行时
manager = create_runtime_manager()
runtimes = manager.list_available_runtimes()

for name in runtimes:
    try:
        await manager.switch_runtime(name)
        result = await manager.execute("测试")
        print(f"✅ {name} 测试通过")
    except Exception as e:
        print(f"❌ {name} 测试失败：{e}")
```

---

## 📖 API 参考

### RuntimeManager

```python
class RuntimeManager:
    def __init__(self, default_runtime: str = "direct")
    async def switch_runtime(self, runtime_name: str = None) -> AgentRuntime
    async def get_runtime(self) -> AgentRuntime
    async def execute(self, task: str, context: Dict = None, config: Dict = None) -> str
    def list_available_runtimes(self) -> Dict[str, RuntimeInfo]
```

### AgentRuntime (抽象基类)

```python
class AgentRuntime(ABC):
    @staticmethod
    def get_info() -> RuntimeInfo
    
    async def initialize(self, config: Dict) -> None
    async def execute(self, task: str, context: Dict, config: Dict) -> str
    async def cleanup(self) -> None
    def supports_tool_calling(self) -> bool
```

---

**文档结束**

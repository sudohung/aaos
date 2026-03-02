# AutoGen LLM 调用流程解析

**日期**: 2026-03-02  
**状态**: ✅ 已实现

---

## 🔍 调用链

```
用户任务
    ↓
RuntimeManager.execute()
    ↓
AutoGenRuntime.execute()
    ↓
AutoGenTaskExecutor.execute()
    ↓
AssistantAgent (AutoGen)
    ↓
OpenAIChatCompletionClient
    ↓
阿里云百炼 API (DashScope)
```

---

## 📁 配置文件

### 1. OpenClaw 配置

**文件**: `/home/hung/.openclaw/openclaw.json`

```json
{
  "models": {
    "providers": {
      "bailian": {
        "baseUrl": "https://coding.dashscope.aliyuncs.com/v1",
        "apiKey": "sk-sp-de6e887faf1f49acbad120766050fdd9"
      }
    }
  }
}
```

### 2. 多 Agent 系统配置

**文件**: `/home/hung/.openclaw/workspace/multi-agent-system/config/llm.yaml`

```yaml
llm:
  dashscope:
    base_url: "https://coding.dashscope.aliyuncs.com/v1"
    api_key: "sk-sp-de6e887faf1f49acbad120766050fdd9"
    models:
      qwen3.5-plus: "qwen3.5-plus"
```

### 3. AutoGen 集成配置

**文件**: `core/autogen_integration.py`

```python
LLM_CONFIG = {
    "model": "qwen3.5-plus",
    "api_key": "sk-sp-de6e887faf1f49acbad120766050fdd9",
    "base_url": "https://coding.dashscope.aliyuncs.com/v1",
    "model_info": {
        "vision": False,
        "function_calling": True,
        "json_output": True,
        "family": "unknown",
        "structured_output": True
    }
}
```

---

## 🛠️ AutoGen 初始化

### OpenAIChatCompletionClient

```python
from autogen_ext.models.openai import OpenAIChatCompletionClient

# AutoGen 内部创建
model_client = OpenAIChatCompletionClient(
    model=LLM_CONFIG["model"],
    api_key=LLM_CONFIG["api_key"],
    base_url=LLM_CONFIG["base_url"],
    model_info=LLM_CONFIG["model_info"]
)
```

### AssistantAgent 创建

```python
from autogen_agentchat.agents import AssistantAgent

agent = AssistantAgent(
    name="researcher",
    system_message="你是研究专家...",
    model_client=model_client  # ← 使用上面创建的客户端
)
```

---

## 🔄 实际调用过程

### 1. 用户调用

```python
from core.runtime_abstraction import create_runtime_manager

manager = create_runtime_manager()
await manager.switch_runtime("autogen")

result = await manager.execute(
    task="研究 AI 行业趋势",
    config={"expert_type": "researcher"}
)
```

### 2. Runtime 层

```python
# runtime_abstraction.py
class RuntimeManager:
    async def execute(self, task, context, config):
        runtime = await self.get_runtime()  # 获取 AutoGenRuntime
        return await runtime.execute(task, context, config)
```

### 3. AutoGenRuntime 层

```python
# autogen_integration.py
class AutoGenRuntime:
    async def execute(self, task, context, config):
        executor = AutoGenTaskExecutor()
        return await executor.execute(
            task=task,
            expert_type=config.get("expert_type", "researcher"),
            max_turns=config.get("max_turns", 10)
        )
```

### 4. AutoGenTaskExecutor 层

```python
class AutoGenTaskExecutor:
    async def execute(self, task, expert_type, max_turns):
        # 创建 Agent
        expert = factory.create_agent(
            name=expert_type,
            system_message=EXPERT_PROMPTS[expert_type]
        )
        
        # 创建用户代理
        user_proxy = factory.create_user_proxy()
        
        # 创建团队
        team = RoundRobinGroupChat([user_proxy, expert], ...)
        
        # 执行对话
        result = await team.run(task=task)
        
        return result.messages[-1].content
```

### 5. AutoGen 内部调用

```python
# AutoGen 内部
async def run(task):
    # AutoGen 调用 LLM
    response = await model_client.create(
        messages=[
            {"role": "system", "content": "你是研究专家..."},
            {"role": "user", "content": task}
        ]
    )
    
    return response.content
```

### 6. HTTP 请求

```python
# OpenAIChatCompletionClient 内部
POST https://coding.dashscope.aliyuncs.com/v1/chat/completions
Headers:
  Authorization: Bearer sk-sp-de6e887faf1f49acbad120766050fdd9
  Content-Type: application/json

Body:
{
  "model": "qwen3.5-plus",
  "messages": [
    {"role": "system", "content": "你是研究专家..."},
    {"role": "user", "content": "研究 AI 行业趋势"}
  ],
  "max_tokens": 4096
}
```

---

## 📊 配置加载流程

### 启动时加载

```python
# 系统启动时
1. 读取 openclaw.json
   ↓
2. 提取 bailian 配置
   ↓
3. 写入 config/llm.yaml
   ↓
4. AutoGen 读取 llm.yaml
   ↓
5. 创建 OpenAIChatCompletionClient
   ↓
6. 准备就绪
```

---

## 🔐 API Key 管理

### 当前状态

- ✅ API Key 已配置
- ✅ 从 OpenClaw 配置继承
- ✅ 存储在 config/llm.yaml
- ✅ AutoGen 自动使用

### 安全性

```
⚠️ 当前配置:
- API Key 明文存储
- 无加密
- 无轮换机制

✅ 建议改进:
- 使用环境变量
- 加密存储
- 定期轮换
```

---

## 🎯 为什么没问你要 API Key？

### 原因

1. **已配置**: API Key 在 OpenClaw 配置中已有
2. **自动继承**: 多 Agent 系统从 OpenClaw 继承配置
3. **统一管理**: 所有 LLM 调用使用相同配置

### 配置位置

```bash
# OpenClaw 配置
/home/hung/.openclaw/openclaw.json

# 多 Agent 配置
/home/hung/.openclaw/workspace/multi-agent-system/config/llm.yaml
```

---

## 📋 验证方法

### 1. 检查配置

```bash
cat /home/hung/.openclaw/openclaw.json | grep -A5 bailian
```

### 2. 测试调用

```python
from core.autogen_integration import AutoGenTaskExecutor
import asyncio

async def test():
    executor = AutoGenTaskExecutor()
    result = await executor.execute("你好", "researcher", 3)
    print(result)

asyncio.run(test())
```

### 3. 查看日志

```bash
# 查看 API 调用日志
tail -f /home/hung/.openclaw/workspace/multi-agent-system/memory/logs/*.log
```

---

## ✅ 总结

**AutoGen LLM 调用**:
1. ✅ 使用 OpenClaw 配置的 API Key
2. ✅ 通过 OpenAIChatCompletionClient 调用
3. ✅ 访问阿里云百炼 API
4. ✅ 无需额外配置

**配置链**:
```
OpenClaw → llm.yaml → AutoGen → DashScope API
```

**安全性**: ⚠️ 需改进（建议加密存储）

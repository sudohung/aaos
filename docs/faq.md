# 多 Agent 系统 - 常见问题 (FAQ)

---

## 📋 目录

1. [安装和配置](#安装和配置)
2. [使用问题](#使用问题)
3. [性能问题](#性能问题)
4. [错误处理](#错误处理)
5. [扩展开发](#扩展开发)

---

## 安装和配置

### Q: 如何安装依赖？

**A**: 
```bash
cd /home/hung/.openclaw/workspace/multi-agent-system
pip3 install httpx pyyaml
```

---

### Q: API Key 如何配置？

**A**: 编辑 `config/llm.yaml`:
```yaml
llm:
  dashscope:
    base_url: "https://coding.dashscope.aliyuncs.com/v1"
    api_key: "sk-your-api-key"  # 替换为你的 API Key
```

API Key 可以从阿里云百炼控制台获取。

---

### Q: 如何验证配置是否正确？

**A**: 
```bash
python3 main.py config
```

或运行测试：
```bash
python3 tests/test_e2e.py
```

---

## 使用问题

### Q: 如何提交任务？

**A**: 
```bash
python3 main.py submit "任务描述"
```

或使用 Python API:
```python
from core.orchestrator import Orchestrator

orchestrator = Orchestrator()
result = await orchestrator.run("任务描述")
```

---

### Q: 如何查询任务状态？

**A**: 
```bash
# 列出所有任务
python3 main.py list

# 查询特定任务
python3 main.py status <task_id>
```

---

### Q: 如何创建新专家类型？

**A**: 
```python
from core.dynamic_factory import DynamicAgentFactory

factory = DynamicAgentFactory()

expert_id = await factory.create_expert_type(
    name="financial_analyst",
    description="财务分析专家",
    capabilities=["财报分析", "估值建模"]
)
```

---

### Q: 多 Agent 如何协作？

**A**: 
```python
from core.collaboration import AutonomousAgent

agent = AutonomousAgent(config)
results = await agent.collaborate(
    task="复杂任务",
    required_expertise=["researcher", "writer"]
)
```

---

### Q: 如何查看任务执行日志？

**A**: 日志文件位于：
```
memory/logs/mas_YYYYMMDD.log
```

---

## 性能问题

### Q: 任务执行慢怎么办？

**A**: 可能原因：
1. 网络问题 - 检查网络连接
2. 模型响应慢 - 使用更快的模型 (如 `glm-4.7`)
3. 任务复杂 - 分解为多个小任务

优化建议：
```yaml
# config/llm.yaml
llm:
  default:
    model: "glm-4.7"  # 快速模型
    timeout: 60       # 减少超时时间
```

---

### Q: 如何优化并发性能？

**A**: 当前版本支持顺序执行，并发执行将在后续版本支持。

临时方案：
```python
# 并行执行多个独立任务
import asyncio

tasks = [
    orchestrator.run("任务 1"),
    orchestrator.run("任务 2"),
    orchestrator.run("任务 3")
]

results = await asyncio.gather(*tasks)
```

---

### Q: API 调用成本高怎么办？

**A**: 
1. 使用更便宜的模型 (`glm-4.7` vs `qwen3.5-plus`)
2. 减少 `max_tokens`
3. 优化 Prompt，减少冗余

```yaml
llm:
  default:
    model: "glm-4.7"  # 成本更低
```

---

## 错误处理

### Q: 遇到 "API 请求失败：401" 错误

**A**: API Key 无效或过期。

解决：
1. 检查 `config/llm.yaml` 中的 `api_key`
2. 确认 API Key 格式正确
3. 联系 API 提供商确认状态

---

### Q: 遇到 "执行超时" 错误

**A**: 任务执行时间超过设置的超时时间。

解决：
1. 增加 `timeout` 值
2. 简化任务描述
3. 使用更快的模型

```yaml
llm:
  default:
    timeout: 300  # 增加到 5 分钟
```

---

### Q: 遇到 "专家类型不存在" 错误

**A**: 使用了未定义的专家类型。

解决：
1. 使用预定义专家 (planner/researcher/coder/writer/reviewer)
2. 或动态创建新专家

```python
expert_id = await factory.create_expert_type(
    name="my_expert",
    description="我的专家",
    capabilities=["能力 1", "能力 2"]
)
```

---

### Q: 任务分解失败怎么办？

**A**: 可能原因：
1. 任务描述太简单
2. LLM 理解偏差

解决：
1. 提供更详细的任务描述
2. 指定需要的步骤
3. 手动规划任务

---

### Q: 输出质量不高怎么办？

**A**: 
1. 使用更强大的模型 (`qwen3-max-thinking`)
2. 提供更详细的 Prompt
3. 添加示例
4. 使用 reviewer 专家审核

```python
# 使用强大模型
config = AgentConfig(model="qwen3-max-thinking")

# 添加审核步骤
orchestrator.run("任务 + 请审核输出质量")
```

---

## 扩展开发

### Q: 如何添加新的专家类型？

**A**: 
1. 使用动态工厂创建：
```python
await factory.create_expert_type(...)
```

2. 或手动添加 Prompt 模板：
```markdown
# prompts/my_expert.md

# 我的专家

## 角色定义
...
```

---

### Q: 如何自定义记忆系统？

**A**: 继承 `MemoryManager` 类：
```python
from core.memory import MemoryManager

class CustomMemory(MemoryManager):
    async def custom_method(self):
        # 自定义实现
        pass
```

---

### Q: 如何添加新的消息类型？

**A**: 在 `collaboration.py` 中添加：
```python
class MessageType(Enum):
    MY_NEW_TYPE = "my_new_type"
```

---

### Q: 如何集成外部工具？

**A**: 
1. 创建工具模块
2. 在 Agent 中调用

```python
# tools/my_tool.py
def my_function(param):
    return result

# 在 Agent 中使用
from tools.my_tool import my_function
result = my_function(param)
```

---

## 其他问题

### Q: 支持哪些 LLM 模型？

**A**: 当前支持阿里云百炼的所有模型：
- `qwen3.5-plus` (默认)
- `qwen3-max-thinking` (复杂任务)
- `glm-4.7` (快速任务)

---

### Q: 是否支持离线使用？

**A**: 不支持。系统需要调用 LLM API，需要网络连接。

---

### Q: 数据安全性如何保证？

**A**: 
1. 所有数据本地存储
2. API 调用使用 HTTPS 加密
3. API Key 存储在配置文件中，注意权限设置

---

### Q: 如何备份数据？

**A**: 备份 `memory/` 目录：
```bash
tar -czf memory_backup.tar.gz memory/
```

---

### Q: 如何升级到新版本？

**A**: 
1. 备份当前代码和数据
2. 拉取最新代码
3. 运行测试验证
4. 恢复数据

---

## 获取帮助

### 文档
- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计
- [README.md](../README.md) - 项目说明
- [QUICKSTART.md](../QUICKSTART.md) - 快速入门
- [examples.md](./examples.md) - 使用示例
- [api.md](./api.md) - API 文档

### 技术支持
- 查看日志文件：`memory/logs/`
- 运行测试：`python3 tests/test_e2e.py`
- 提交 issue 到项目仓库

---

**版本**: 1.0.0  
**最后更新**: 2026-03-01

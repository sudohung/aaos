# 多 Agent 系统 - 使用示例合集

本文档提供完整的使用示例，帮助用户快速上手。

---

## 📋 目录

1. [基础使用](#基础使用)
2. [动态创建专家](#动态创建专家)
3. [A2A 协作](#a2a-协作)
4. [复杂任务示例](#复杂任务示例)
5. [最佳实践](#最佳实践)

---

## 基础使用

### 示例 1: 简单研究任务

```bash
# 通过 CLI 提交任务
python3 main.py submit "研究 2026 年 AI 行业发展趋势"
```

**Python API**:
```python
from core.orchestrator import Orchestrator

orchestrator = Orchestrator()
result = await orchestrator.run("研究 2026 年 AI 行业发展趋势")
print(result)
```

---

### 示例 2: 编程任务

```bash
python3 main.py submit "用 Python 写一个快速排序算法，包含测试用例"
```

**输出**:
```markdown
# 快速排序算法

## 实现代码

```python
def quicksort(arr):
    if len(arr) <= 1:
        return arr
    
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    
    return quicksort(left) + middle + quicksort(right)

# 测试用例
assert quicksort([3,6,8,10,1,2,1]) == [1,1,2,3,6,8,10]
assert quicksort([]) == []
assert quicksort([1]) == [1]
```

## 复杂度分析
- 时间复杂度：O(n log n) 平均，O(n²) 最坏
- 空间复杂度：O(log n)
```

---

### 示例 3: 写作任务

```bash
python3 main.py submit "写一篇 500 字的科普文章，介绍量子计算的基本原理"
```

---

## 动态创建专家

### 示例 4: 创建财务分析专家

```python
from core.dynamic_factory import DynamicAgentFactory

factory = DynamicAgentFactory()

# 创建新专家类型
expert_id = await factory.create_expert_type(
    name="financial_analyst",
    description="财务分析专家，擅长财报分析、估值建模、投资建议",
    capabilities=[
        "财报分析",
        "财务比率计算",
        "估值建模",
        "投资建议"
    ],
    examples=[
        "分析某上市公司财务状况",
        "计算关键财务比率并解读",
        "给出股票估值和投资建议"
    ],
    task_context="用于分析 A 股上市公司财报"
)

print(f"创建成功：{expert_id}")

# 使用新专家
agent = await factory.create_agent(expert_id, "task_001")
await agent.initialize()

result = await agent.execute("分析贵州茅台 2025 年财报")
print(result.output)

await agent.cleanup()
```

---

### 示例 5: 创建法律专家

```python
expert_id = await factory.create_expert_type(
    name="legal_advisor",
    description="法律顾问，擅长合同法、公司法、知识产权保护",
    capabilities=[
        "合同审查",
        "法律风险评估",
        "知识产权保护",
        "法律意见出具"
    ],
    examples=[
        "审查商业合同条款",
        "评估公司法律风险",
        "提供知识产权保护建议"
    ]
)
```

---

## A2A 协作

### 示例 6: 自主协作

```python
from core.collaboration import AutonomousAgent, AgentConfig

# 创建自主 Agent
config = AgentConfig(
    id="autonomous_001",
    name="自主 Agent",
    expert_type="researcher"
)

agent = AutonomousAgent(config)

# 自主发起协作
results = await agent.collaborate(
    task="研究 AI 行业趋势并撰写研究报告",
    required_expertise=["researcher", "writer", "reviewer"]
)

# 查看各 Agent 的执行结果
for agent_id, result in results.items():
    print(f"{agent_id}: {result}")
```

---

### 示例 7: 手动协作请求

```python
from core.collaboration import A2ACollaborationHub

hub = A2ACollaborationHub()

# 发起协作请求
session_id = await hub.request_collaboration(
    from_agent="agent_001",
    to_expert_type="researcher",
    task_description="研究新能源汽车市场",
    time_commitment=600  # 10 分钟
)

# 等待响应
responses = await hub.wait_for_responses(session_id, timeout=30.0)

# 处理响应
for response in responses:
    if response.collaboration_status.value == "accepted":
        # 委托任务
        await hub.delegate_task(
            session_id=session_id,
            to_agent=response.from_agent,
            task_description="研究新能源汽车市场",
            division="负责市场调研部分"
        )
```

---

### 示例 8: 信息共享

```python
# 共享信息给其他 Agent
await hub.share_information(
    from_agent="agent_001",
    to_agents=["agent_002", "agent_003"],
    information="已发现关键市场数据：2025 年新能源汽车销量增长 45%",
    context="市场调研任务"
)
```

---

## 复杂任务示例

### 示例 9: 上市公司分析

```python
from core.orchestrator import Orchestrator

orchestrator = Orchestrator()

# 复杂任务：多步骤分析
result = await orchestrator.run("""
分析贵州茅台 (600519.SH) 的投资价值，包括：
1. 财务状况分析（营收、利润、现金流）
2. 行业地位分析（市场份额、竞争优势）
3. 估值分析（PE、PB、DCF 估值）
4. 风险分析（政策风险、市场风险）
5. 投资建议（买入/持有/卖出，目标价）
""")

print(result)
```

---

### 示例 10: 软件开发任务

```python
result = await orchestrator.run("""
开发一个待办事项管理应用，要求：
1. 需求分析（功能列表、用户故事）
2. 技术选型（前端、后端、数据库）
3. 数据库设计（表结构、关系）
4. API 设计（RESTful 接口）
5. 核心代码实现（Python + FastAPI）
6. 测试用例
7. 部署方案
""")
```

---

### 示例 11: 市场研究报告

```python
result = await orchestrator.run("""
撰写 2026 年中国人工智能行业市场研究报告，包括：
1. 市场规模和增长趋势
2. 产业链分析（上游、中游、下游）
3. 竞争格局（主要玩家、市场份额）
4. 技术发展趋势
5. 政策环境分析
6. 投资机会和风险
7. 结论和建议

要求：数据准确、逻辑清晰、不少于 5000 字
""")
```

---

## 最佳实践

### 1. 任务描述技巧

**✅ 好的描述**:
```
分析贵州茅台 2025 年财报，包括：
- 营收和利润增长情况
- 毛利率和净利率变化
- 现金流状况
- 与同行业对比
- 投资建议
```

**❌ 不好的描述**:
```
分析茅台财报
```

---

### 2. 选择合适的专家

| 任务类型 | 推荐专家 |
|----------|----------|
| 信息搜索/分析 | researcher |
| 编程/代码审查 | coder |
| 文档/文章写作 | writer |
| 质量审核 | reviewer |
| 任务规划 | planner |
| 专业领域 | 动态创建 |

---

### 3. 协作使用建议

```python
# 单 Agent 能完成的任务
result = await agent.execute("简单任务")

# 需要多专家协作
results = await agent.collaborate(
    task="复杂任务",
    required_expertise=["researcher", "writer"]
)
```

---

### 4. 错误处理

```python
from core.orchestrator import Orchestrator

orchestrator = Orchestrator()

try:
    result = await orchestrator.run("任务描述")
    print(f"成功：{result}")
except Exception as e:
    print(f"失败：{e}")
    # 查看日志文件获取详细信息
```

---

### 5. 性能优化

```python
# 使用更快的模型
config = AgentConfig(
    model="glm-4.7",  # 快速任务
    timeout=60
)

# 使用更强大的模型
config = AgentConfig(
    model="qwen3-max-thinking",  # 复杂任务
    timeout=300
)
```

---

## 📖 更多资源

- [ARCHITECTURE.md](../ARCHITECTURE.md) - 架构设计
- [README.md](../README.md) - 项目说明
- [QUICKSTART.md](../QUICKSTART.md) - 快速入门

---

**版本**: 1.0.0  
**最后更新**: 2026-03-01

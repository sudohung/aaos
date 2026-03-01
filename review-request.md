# 多 Agent 编排系统设计 - Opencode 评审请求

**评审日期**: 2026-03-01  
**设计版本**: 0.2.0  
**设计状态**: 架构设计完成，待实现

---

## 📋 评审请求

请评审以下多 Agent 编排系统的架构设计，重点关注：

1. **架构合理性** - 模块划分是否清晰？职责是否明确？
2. **设计遗漏** - 是否有重要的模块或机制未考虑？
3. **实现风险** - 哪些部分实现难度大？有什么技术风险？
4. **优化建议** - 有没有更好的设计方案？
5. **优先级建议** - 如果要实现，应该优先实现哪些模块？

---

## 🎯 系统目标

构建一个**轻量级、全自动化**的多 Agent 协作系统：

1. ✅ 零人工干预完成复杂任务
2. ✅ 动态调度多个专家 Agent 协作
3. ✅ A2A 通信实现信息共享和请求协助
4. ✅ 长短期记忆防止长任务丢失上下文
5. ✅ 自纠错机制自动发现和修复问题
6. ✅ 专家培训持续优化 Agent 能力

---

## 🏗️ 整体架构

```
用户接口层 (CLI/API/Web)
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│                  Orchestrator 核心                       │
│  Gateway(任务接收) → Planner(分解) → Scheduler(调度)    │
│  Monitor(监控) → Evaluator(评估)                        │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│                   Agent Runtime                          │
│  Agent Pool (Researcher/Coder/Writer/Reviewer)          │
│  Backend Adapters (Opencode/ClaudeCode/DirectLLM)       │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│                  A2A Communication                       │
│  Message Bus (文件队列) + Protocol Handler              │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│                    Memory System                         │
│  Short-Term(会话) | Medium-Term(任务) | Long-Term(知识) │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│                  Self-Correction                         │
│  Checker → FixGenerator → Retry(3 次) → Escalator       │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│                   Training System                        │
│  DataCollector → PatternAnalyzer → PromptOptimizer      │
│  A/B Testing → ExpertTrainer                            │
└─────────────────────────────────────────────────────────┘
```

---

## 📦 核心模块设计

### 1. 任务分解 (Planner)

**职责**: 将复杂任务分解为可执行的步骤 DAG

**核心功能**:
- 任务分类 (research/coding/writing/composite)
- LLM 分解生成步骤
- DAG 依赖图生成与验证
- 动态调整（执行中根据情况调整计划）

**关键设计**:
```python
class TaskDecomposer:
    async def decompose(task: str) -> TaskPlan:
        # 1. 任务分类
        # 2. LLM 分解
        # 3. 验证步骤
        # 4. 建立依赖图
        # 5. 优化执行顺序
```

---

### 2. Agent 调度系统

**职责**: 管理 Agent 实例池，分配任务

**核心功能**:
- 实例池管理（创建/复用/销毁）
- 能力匹配 + 负载均衡 + 成本优化
- 健康检查与自动替换
- 并发控制

**关键设计**:
```python
class AgentPool:
    async def acquire(expert_type, task_id) -> AgentInstance
    async def release(instance)
    # 状态：CREATING | IDLE | BUSY | UNHEALTHY | TERMINATED
```

---

### 3. A2A 通信协议

**职责**: Agent 间消息传递

**通信模式**:
- Direct (点对点)
- Broadcast (广播)
- PubSub (发布订阅)
- Request-Response (请求 - 响应，带超时重试)

**消息格式**:
```json
{
  "id": "msg_xxx",
  "type": "direct|broadcast|pubsub|request|response",
  "from_agent": "agent_id",
  "to_agent": "agent_id|*",
  "correlation_id": "req_xxx",
  "payload": {...},
  "timeout": 60,
  "ttl": 3600
}
```

---

### 4. 记忆系统 (三层架构)

**短期记忆** (会话级):
- Agent 对话上下文
- 工作缓冲区
- 临时笔记

**中期记忆** (任务级):
- 检查点（每步完成后保存）
- 产出物
- 任务状态

**长期记忆** (持久化):
- 领域知识库
- 最佳实践
- 经验教训

**检查点机制**:
```python
class Checkpoint:
    step_index: int
    context_summary: str  # LLM 压缩摘要
    key_facts: List[str]  # 关键事实
    pending_actions: List[str]
    artifacts: List[str]

async def restore_from_checkpoint(task_id) -> Checkpoint
```

---

### 5. 自纠错 Loop

**流程**: 执行 → 检查 → 修复 → 重试 (最多 3 次) → 升级

**质量检查维度**:
1. 完整性 (是否覆盖所有要求)
2. 准确性 (事实/逻辑检查)
3. 格式 (是否符合规范)
4. 可执行性 (代码是否可运行)
5. 一致性 (与之前产出是否矛盾)

**升级处理**:
- 更换专家类型重试
- 拆分任务为更小子任务
- 返回部分结果
- 请求人工审核

---

### 6. 培训系统

**职责**: 持续优化 Agent 表现

**核心功能**:
- 数据收集 (成功/失败任务记录)
- 模式分析 (LLM 提取成功/失败模式)
- Prompt 优化 (基于模式生成优化版本)
- A/B 测试 (验证优化效果)
- 新专家培训 (从示例学习)

**流程**:
```
收集数据 → 分析模式 → 生成优化 → A/B 测试 → 部署
```

---

## 🔧 技术选型

| 组件 | 选择 | 理由 |
|------|------|------|
| **依赖** | httpx + pyyaml | 轻量，不依赖复杂框架 |
| **Agent 后端** | 可插拔适配器 | Opencode/ClaudeCode/DirectLLM |
| **通信** | 文件队列 + JSON | 零依赖，易调试 |
| **记忆存储** | 文件系统 | 透明，可检查 |
| **并发** | asyncio | 轻量，标准库 |

---

## 📁 目录结构

```
multi-agent-system/
├── core/
│   ├── orchestrator.py
│   ├── agent.py
│   ├── memory.py
│   └── scheduler.py
├── runtimes/
│   ├── opencode.py
│   ├── claudecode.py
│   └── direct_llm.py
├── communication/
│   └── message_bus.py
├── config/
│   ├── agents.yaml
│   └── llm.yaml
├── prompts/
│   ├── planner.md
│   ├── researcher.md
│   └── ...
├── memory/
│   ├── short_term/
│   ├── medium_term/
│   └── long_term/
└── main.py
```

---

## ❓ 评审问题

### 架构层面
1. 7 个核心模块的划分是否合理？有没有重复或遗漏？
2. 三层记忆架构是否必要？会不会过于复杂？
3. 自纠错 Loop 的 3 次重试上限是否合理？
4. Agent 池管理的设计是否能支持高并发？

### 实现层面
5. 文件队列作为消息总线，性能瓶颈在哪里？
6. 检查点机制的实现复杂度如何？
7. A/B 测试系统是否应该作为第一阶段的核心功能？
8. 哪些模块应该优先实现？

### 设计遗漏
9. 是否缺少安全与权限设计？
10. 成本控制和配额管理是否需要？
11. 用户接口 (CLI/API) 应该如何设计？
12. 可观测性（日志/指标/追踪）是否需要考虑？

### 优化建议
13. 有没有更简单的设计能达到相同目标？
14. 哪些部分可以简化而不影响核心功能？
15. 如果只有 1 周时间实现 MVP，应该做哪些？

---

## 📊 设计完整性评估

| 模块 | 设计完整度 | 实现难度 | 优先级 |
|------|------------|----------|--------|
| 基础架构 | 100% | 低 | P0 |
| 任务分解 | 100% | 中 | P0 |
| Agent 调度 | 100% | 中 | P0 |
| A2A 通信 | 100% | 中 | P0 |
| 记忆系统 | 100% | 中 | P0 |
| 自纠错 | 100% | 中 | P1 |
| 培训系统 | 100% | 高 | P2 |
| 安全权限 | 0% | 中 | P1 |
| 成本配额 | 0% | 低 | P1 |
| 用户接口 | 0% | 低 | P0 |
| 可观测性 | 0% | 中 | P1 |

---

**请 Opencode 评审以上设计，提供详细的反馈意见！** 🙏

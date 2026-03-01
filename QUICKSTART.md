# 多 Agent 编排系统 - 快速入门

## 🚀 5 分钟上手

### 1. 安装依赖

```bash
cd /home/hung/.openclaw/workspace/multi-agent-system
pip3 install httpx pyyaml
```

### 2. 配置 LLM API

配置文件：`config/llm.yaml`

```yaml
llm:
  dashscope:
    base_url: "https://coding.dashscope.aliyuncs.com/v1"
    api_key: "sk-your-api-key"  # 替换为你的 API Key
    models:
      qwen3.5-plus: "qwen3.5-plus"
```

### 3. 运行任务

```bash
# 提交任务
python3 main.py submit "研究 2026 年 AI 行业发展趋势"

# 查询状态
python3 main.py status <task_id>

# 列出任务
python3 main.py list

# 查看配置
python3 main.py config
```

---

## 📋 命令说明

### submit - 提交任务

```bash
python3 main.py submit "任务描述"
```

系统会自动：
1. 创建任务
2. 使用 LLM 分解为步骤
3. 调度 Agent 执行
4. 保存结果

### status - 查询状态

```bash
python3 main.py status task_abc123
```

显示：
- 任务状态
- 步骤进度
- 执行结果

### list - 列出任务

```bash
python3 main.py list
```

显示最近 10 个任务。

---

## 🏗️ 系统架构

```
用户命令
    │
    ▼
main.py (CLI)
    │
    ▼
Orchestrator (编排器)
    │
    ├─→ Planner (任务分解)
    ├─→ Agent Pool (Agent 调度)
    └─→ Memory (记忆系统)
            │
            ▼
        Agent (DirectLLM API)
```

---

## 📁 目录结构

```
multi-agent-system/
├── core/
│   ├── agent.py          # Agent 运行时
│   ├── orchestrator.py   # 任务编排器
│   ├── memory.py         # 记忆系统
│   ├── self_correction.py # 自纠错 Loop
│   └── logger.py         # 日志系统
├── config/
│   └── llm.yaml          # LLM 配置
├── prompts/
│   ├── planner.md
│   ├── researcher.md
│   ├── coder.md
│   ├── writer.md
│   └── reviewer.md
├── memory/
│   ├── tasks/            # 任务数据
│   ├── agents/           # Agent 记忆
│   └── shared/           # 共享数据
├── main.py               # CLI 入口
└── README.md             # 本文档
```

---

## 🔧 配置说明

### LLM 配置 (config/llm.yaml)

```yaml
llm:
  dashscope:
    base_url: "https://coding.dashscope.aliyuncs.com/v1"
    api_key: "sk-xxx"
    models:
      qwen3.5-plus: "qwen3.5-plus"  # 默认
      qwen3-max-thinking: "qwen3-max-2026-01-23"  # 复杂任务
      glm-4.7: "glm-4.7"  # 快速任务
  
  default:
    provider: "dashscope"
    model: "qwen3.5-plus"
    timeout: 120  # 秒
    max_retries: 3
```

---

## 📊 使用示例

### 示例 1: 研究任务

```bash
python3 main.py submit "研究 2026 年 AI 行业发展趋势，写一份报告"
```

输出：
```
📋 任务已创建：task_abc123
🔍 正在规划任务...
分解为 4 个步骤

⚙️  开始执行任务...
📍 执行步骤 1/4: researcher - 搜索 AI 行业信息...
✅ 步骤 1 完成
📍 执行步骤 2/4: analyst - 分析行业趋势...
✅ 步骤 2 完成
📍 执行步骤 3/4: writer - 撰写报告...
✅ 步骤 3 完成
📍 执行步骤 4/4: reviewer - 审核报告...
✅ 步骤 4 完成

✅ 任务完成！
```

### 示例 2: 编程任务

```bash
python3 main.py submit "用 Python 写一个快速排序算法"
```

### 示例 3: 写作任务

```bash
python3 main.py submit "写一篇关于气候变化的科普文章"
```

---

## ⚠️ 常见问题

### Q: API 调用超时
**A**: 检查网络连接，增加 `config/llm.yaml` 中的 `timeout` 值

### Q: 任务分解失败
**A**: 任务描述可能太简单，尝试更详细的描述

### Q: 输出质量不高
**A**: 尝试使用更好的模型 (如 `qwen3-max-thinking`)

---

## 📖 更多文档

- [ARCHITECTURE.md](./ARCHITECTURE.md) - 完整架构设计
- [memory/development-log.md](./memory/development-log.md) - 开发日志

---

**许可证**: MIT  
**版本**: 0.1.0

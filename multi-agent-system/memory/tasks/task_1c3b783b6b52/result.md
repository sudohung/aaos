# 步骤 1

**任务**: 读取 README.md 并总结

**状态**: completed

**结果**:

# 🤖 多 Agent 编排系统

> 轻量级、低依赖的多 Agent 任务编排系统

**状态**: 🚧 开发中 (MVP)  
**版本**: 0.1.0  
**最后更新**: 2026-03-01

---

## 📐 架构文档

详细架构设计见：[ARCHITECTURE.md](./ARCHITECTURE.md)

开发进度见：[memory/development-log.md](./memory/development-log.md)

---

## 🚀 快速开始

### 1. 安装依赖

```bash
cd multi-agent-system
pip install -r requirements.txt
```

### 2. 配置 LLM

```bash
# 复制配置模板
cp config/llm.yaml.example config/llm.yaml

# 编辑配置，填入 API Key
vim config/llm.yaml
```

### 3. 运行任务

```bash
# 提交并运行任务
python main.py submit "研究 2026 年 AI 行业发展趋势"

# 查询任务状态
python main.py status <task_id>

# 列出所有任务
python main.py list

# 显示配置
python main.py config
```

---

## 📁 目录结构

```
multi-agent-system/
├── core/                    # 核心模块
│   ├── agent.py            # Agent 抽象 + Opencode 后端
│   └── orchestrator.py     # 任务编排器
├── config/                  # 配置文件
│   ├── llm.yaml.example    # LLM 配置模板
│   └── agents.yaml.example # Agent 配置模板
├── prompts/                 # Prompt 模板
│   ├── planner.md
│   ├── researcher.md
│   ├── coder.md
│   ├── writer.md
│   └── reviewer.md
├── memory/                  # 运行时数据
│   ├── tasks/              # 任务状态
│   ├── development-log.md  # 开发日志
│   └── ...
├── main.py                  # CLI 入口
├── requirements.txt         # 依赖
└── ARCHITECTURE.md          # 架构设计
```

---

## 🎯 MVP 功能

- ✅ 任务提交和运行
- ✅ LLM 任务分解
- ✅ Opencode 后端调用
- ✅ 任务状态追踪
- 🚧 自纠错 Loop
- 🚧 Agent 池管理
- 🚧 完整记忆系统

---

## 📊 开发进度

| 模块 | 状态 | 优先级 |
|------|------|--------|
| Agent 运行时 | ✅ 完成 | P0 |
| 任务编排器 | ✅ 完成 | P0 |
| CLI 接口 | ✅ 完成 | P0 |
| 记忆系统 | 🚧 进行中 | P1 |
| 自纠错 Loop | ⏳ 待实现 | P1 |
| Agent 池 | ⏳ 待实现 | P2 |

---

## 🦞 开发团队

- 架构设计：QQ 糖
- 定时任务：每小时自动检查进度

---

**许可证**: MIT  
**问题反馈**: 提交到 workspace issues

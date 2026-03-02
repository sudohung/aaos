# 步骤 2

**任务**: 根据规范撰写测试日志文件的内容模板，包含时间戳、事件类型及关键参数

**状态**: completed

**结果**:

# 多智能体系统测试日志文件内容模板规范

## 1. 概述

本文档旨在定义多智能体系统（Multi-Agent System, MAS）测试日志文件的标准内容模板。统一的日志格式对于系统调试、行为审计、性能分析及故障排查至关重要。本规范强制要求每条日志记录必须包含 **时间戳**、**事件类型** 及 **关键参数** 三大核心要素。

## 2. 核心字段定义

所有日志条目必须包含以下基础字段，以确保日志的可解析性与一致性。

| 字段名称 | 英文名称 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| **时间戳** | `timestamp` | String | 是 | 记录事件发生的精确时间，建议采用 ISO 8601 标准格式。 |
| **事件类型** | `event_type` | String | 是 | 标识事件的分类（如：系统启动、 agent 通信、任务执行、错误异常）。 |
| **关键参数** | `parameters` | Object | 是 | 包含事件相关的上下文数据（如：Agent ID、任务 ID、状态码、消息内容）。 |
| **日志级别** | `level` | String | 是 | 标识日志严重程度（INFO, WARN, ERROR, DEBUG）。 |
| **来源模块** | `source` | String | 否 | 标识产生日志的具体模块或组件名称。 |

## 3. 日志格式模板

为兼顾机器解析效率与人类可读性，提供以下两种推荐格式。

### 3.1 结构化格式（JSON）
**适用场景：** 自动化日志分析系统、ELK Stack、Splunk 等日志聚合平台。

```json
{
  "timestamp": "YYYY-MM-DDTHH:MM:SS.sssZ",
  "level": "INFO | WARN | ERROR | DEBUG",
  "event_type": "SYSTEM_START | AGENT_ACTION | COMMUNICATION | TASK_COMPLETE | EXCEPTION",
  "source": "module_name",
  "parameters": {
    "agent_id": "agent_001",
    "task_id": "task_12345",
    "status": "success | failed | pending",
    "details": "Specific context data..."
  }
}
```

### 3.2 线性文本格式（Plain Text）
**适用场景：** 终端直接查看、`grep` 快速检索、轻量级部署环境。

```text
[时间戳] [日志级别] [事件类型] [来源模块] - 关键参数描述
```

**模板示例：**
```text
[2023-10-27T10:00:00.123Z] [INFO] [AGENT_ACTION] [Coordinator] - agent_id=agent_001, task_id=task_12345, status=success
```

## 4. 日志条目示例

以下示例展示了不同场景下符合规范的日志内容。

### 4.1 系统启动事件
```json
{
  "timestamp": "2023-10-27T09:00:00.000Z",
  "level": "INFO",
  "event_type": "SYSTEM_START",
  "source": "MainController",
  "parameters": {
    "version": "1.0.2",
    "environment": "test",
    "config_path": "/home/hung/.openclaw/workspace/multi-agent-system/config.yaml"
  }
}
```

### 4.2 智能体通信事件
```json
{
  "timestamp": "2023-10-27T09:05:23.456Z",
  "level": "DEBUG",
  "event_type": "COMMUNICATION",
  "source": "MessageBus",
  "parameters": {
    "sender_id": "agent_001",
    "receiver_id": "agent_002",
    "message_type": "REQUEST_PROPOSAL",
    "payload_size": 1024
  }
}
```

### 4.3 任务执行异常事件
```json
{
  "timestamp": "2023-10-27T09:10:45.789Z",
  "level": "ERROR",
  "event_type": "EXCEPTION",
  "source": "TaskExecutor",
  "parameters": {
    "agent_id": "agent_003",
    "task_id": "task_99999",
    "error_code": "E_TIMEOUT",
    "error_message": "Connection timed out after 30s"
  }
}
```

## 5. 实施指南与最佳实践

### 5.1 时间戳规范
*   **时区：** 统一使用 UTC 时间（后缀 `Z`），或在时间戳中明确标注时区偏移量（如 `+08:00`）。
*   **精度：** 至少精确到毫秒（`sss`），以便分析高并发下的事件顺序。

### 5.2 事件类型枚举
建议建立统一的事件类型字典，避免随意命名。常见类型包括：
*   `LIFECYCLE`: 生命周期事件（启动、停止、重启）。
*   `PERCEPTION`: 感知事件（传感器数据接收）。
*   `DECISION`: 决策事件（策略选择、路径规划）。
*   `ACTION`: 执行事件（移动、操作物体）。
*   `COMMUNICATION`: 通信事件（发送、接收消息）。

### 5.3 关键参数敏感性
*   **脱敏处理：** `parameters` 字段中严禁记录明文密码、API Key 或个人隐私信息（PII）。
*   **大小限制：** 单个日志条目的 `parameters` 内容建议限制在 4KB 以内，防止日志文件膨胀过快。

### 5.4 文件管理
*   **命名规范：** `mas_test_YYYYMMDD.log` 或 `agent_<id>_log.txt`。
*   **轮转策略：** 建议配置日志轮转（Log Rotation），单文件大小超过 100MB 或每日进行切割。

## 6. 附录：快速复制模板

### JSON 模板片段
```json
{
  "timestamp": "",
  "level": "",
  "event_type": "",
  "source": "",
  "parameters": {}
}
```

### 文本模板片段
```text
[{}] [{}] [{}] [{}] - {}
```

---
**版本记录：**
*   v1.0 - 初始版本制定
*   适用路径参考：`/home/hung/.openclaw/workspace/multi-agent-system/memory/test-logs`
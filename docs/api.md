# 多 Agent 系统 - API 文档

本文档提供完整的 API 参考。

---

## 📋 目录

1. [核心类](#核心类)
2. [Agent 模块](#agent-模块)
3. [编排器模块](#编排器模块)
4. [动态工厂模块](#动态工厂模块)
5. [协作模块](#协作模块)
6. [记忆模块](#记忆模块)
7. [自纠错模块](#自纠错模块)

---

## 核心类

### AgentConfig

Agent 配置数据类。

```python
@dataclass
class AgentConfig:
    id: str                      # Agent 唯一 ID
    name: str                    # Agent 名称
    expert_type: str             # 专家类型
    backend: str = "direct"      # 后端类型
    model: str = "qwen3.5-plus"  # LLM 模型
    prompt_file: str             # Prompt 文件路径
    timeout: int = 120           # 超时时间 (秒)
    max_retries: int = 3         # 最大重试次数
    api_key: str = ""            # API Key
    base_url: str = ""           # API 基础 URL
```

---

### AgentContext

Agent 上下文数据类。

```python
@dataclass
class AgentContext:
    task_id: str                          # 任务 ID
    step_index: int = 0                   # 步骤索引
    previous_results: List[str]           # 之前步骤结果
    shared_state: Dict[str, Any]          # 共享状态
    created_at: float                     # 创建时间
```

---

### ExecutionResult

执行结果数据类。

```python
@dataclass
class ExecutionResult:
    success: bool              # 是否成功
    output: str                # 输出内容
    error: Optional[str]       # 错误信息
    execution_time: float      # 执行时间 (秒)
    attempts: int              # 尝试次数
```

---

## Agent 模块

### create_agent

创建 Agent 实例的工厂函数。

**签名**:
```python
def create_agent(
    expert_type: str,
    task_id: str,
    workspace_dir: str = None
) -> Agent
```

**参数**:
- `expert_type`: 专家类型 (planner/researcher/coder/writer/reviewer)
- `task_id`: 任务 ID
- `workspace_dir`: 工作目录

**返回**:
- `Agent`: Agent 实例

**示例**:
```python
agent = create_agent("researcher", "task_001")
await agent.initialize()
result = await agent.execute("研究 AI 行业趋势")
await agent.cleanup()
```

---

### Agent 类

Agent 实例基类。

**方法**:

#### initialize()

初始化 Agent。

```python
async def initialize() -> None
```

#### execute()

执行任务。

```python
async def execute(
    task: str,
    context: Optional[AgentContext] = None
) -> ExecutionResult
```

**参数**:
- `task`: 任务描述
- `context`: 执行上下文

**返回**:
- `ExecutionResult`: 执行结果

#### cleanup()

清理资源。

```python
async def cleanup() -> None
```

---

### DirectLLMRuntime 类

Direct LLM API 运行时。

**方法**:

#### initialize()

```python
async def initialize(config: AgentConfig) -> None
```

#### execute()

```python
async def execute(
    task: str,
    context: AgentContext,
    config: AgentConfig
) -> ExecutionResult
```

#### _call_llm()

调用 LLM API。

```python
async def _call_llm(prompt: str, config: AgentConfig) -> str
```

---

## 编排器模块

### Orchestrator 类

任务编排器。

**初始化**:
```python
orchestrator = Orchestrator(
    workspace_dir="/path/to/workspace",
    config_file="/path/to/config.yaml"
)
```

**方法**:

#### submit_task()

提交任务。

```python
async def submit_task(description: str) -> str
```

**返回**: `task_id`

#### plan_task()

规划任务。

```python
async def plan_task(task_id: str) -> TaskPlan
```

**返回**: `TaskPlan` 任务计划

#### execute_task()

执行任务。

```python
async def execute_task(task_id: str) -> str
```

**返回**: 执行结果

#### run()

一键运行（提交 + 规划 + 执行）。

```python
async def run(description: str) -> str
```

**返回**: 最终结果

---

## 动态工厂模块

### DynamicAgentFactory 类

动态 Agent 工厂。

**初始化**:
```python
factory = DynamicAgentFactory(workspace_dir="/path/to/workspace")
```

**方法**:

#### create_expert_type()

创建新专家类型。

```python
async def create_expert_type(
    name: str,
    description: str,
    capabilities: List[str],
    examples: List[str] = None,
    task_context: str = None
) -> str
```

**参数**:
- `name`: 专家名称
- `description`: 专家描述
- `capabilities`: 能力列表
- `examples`: 示例任务
- `task_context`: 任务上下文

**返回**: `expert_id` 专家类型 ID

#### create_agent()

创建 Agent 实例。

```python
async def create_agent(
    expert_id: str,
    task_id: str,
    workspace_dir: str = None
) -> Agent
```

**返回**: `Agent` 实例

#### list_experts()

列出所有专家。

```python
def list_experts() -> Dict[str, str]
```

**返回**: `{expert_id: name}` 字典

#### get_expert()

获取专家定义。

```python
def get_expert(expert_id: str) -> Optional[ExpertDefinition]
```

---

## 协作模块

### A2ACollaborationHub 类

A2A 协作中心。

**初始化**:
```python
hub = A2ACollaborationHub(workspace_dir="/path/to/workspace")
```

**方法**:

#### request_collaboration()

请求协作。

```python
async def request_collaboration(
    from_agent: str,
    to_expert_type: str,
    task_description: str,
    required_capabilities: List[str] = None,
    time_commitment: int = 300
) -> str
```

**返回**: `session_id` 协作会话 ID

#### respond_to_collaboration()

响应协作请求。

```python
async def respond_to_collaboration(
    session_id: str,
    from_agent: str,
    accept: bool,
    counter_proposal: str = None
) -> bool
```

#### delegate_task()

委托任务。

```python
async def delegate_task(
    session_id: str,
    to_agent: str,
    task_description: str,
    division: str
) -> bool
```

#### share_information()

共享信息。

```python
async def share_information(
    from_agent: str,
    to_agents: List[str],
    information: str,
    context: str = None
) -> bool
```

#### wait_for_responses()

等待响应。

```python
async def wait_for_responses(
    session_id: str,
    timeout: float = 60.0
) -> List[CollaborationMessage]
```

---

### CollaborationMessage 类

协作消息数据类。

**属性**:
```python
@dataclass
class CollaborationMessage:
    id: str                           # 消息 ID
    type: MessageType                 # 消息类型
    from_agent: str                   # 发送者
    to_agent: str                     # 接收者
    subject: str                      # 主题
    content: str                      # 内容
    collaboration_id: str             # 协作会话 ID
    collaboration_status: Status      # 协作状态
    timestamp: float                  # 时间戳
```

---

## 记忆模块

### MemoryManager 类

记忆管理器。

**初始化**:
```python
memory = MemoryManager(workspace_dir="/path/to/workspace")
```

**方法**:

#### get_task_context()

获取任务上下文。

```python
async def get_task_context(task_id: str) -> Dict
```

#### save_task_result()

保存任务结果。

```python
async def save_task_result(task_id: str, result: str) -> None
```

#### store_knowledge()

存储知识。

```python
async def store_knowledge(
    domain: str,
    title: str,
    content: str
) -> None
```

#### search_knowledge()

搜索知识。

```python
async def search_knowledge(
    query: str,
    domain: str = None,
    top_k: int = 5
) -> List[Dict]
```

---

## 自纠错模块

### SelfCorrectionLoop 类

自纠错循环。

**初始化**:
```python
loop = SelfCorrectionLoop(workspace_dir="/path/to/workspace")
```

**方法**:

#### execute_with_correction()

执行并自纠错。

```python
async def execute_with_correction(
    agent: Agent,
    task: str,
    quality_criteria: dict
) -> ExecutionResult
```

---

### execute_with_self_correction()

执行包装器函数。

```python
async def execute_with_self_correction(
    agent: Agent,
    task: str,
    context: AgentContext = None,
    max_retries: int = 3
) -> ExecutionResult
```

---

## CLI 命令

### submit

提交任务。

```bash
python3 main.py submit "任务描述"
```

### status

查询状态。

```bash
python3 main.py status <task_id>
```

### list

列出任务。

```bash
python3 main.py list
```

### config

显示配置。

```bash
python3 main.py config
```

---

## 错误处理

### 常见错误

| 错误 | 原因 | 解决方案 |
|------|------|----------|
| `API 请求失败：401` | API Key 无效 | 检查 config/llm.yaml |
| `执行超时` | 任务复杂或网络问题 | 增加 timeout 值 |
| `专家类型不存在` | 使用了未定义的专家 | 使用预定义或动态创建 |
| `LLM 调用失败` | 网络或 API 问题 | 检查网络连接 |

### 错误处理示例

```python
from core.orchestrator import Orchestrator

orchestrator = Orchestrator()

try:
    result = await orchestrator.run("任务描述")
except TimeoutError as e:
    print(f"超时：{e}")
except ValueError as e:
    print(f"参数错误：{e}")
except Exception as e:
    print(f"未知错误：{e}")
```

---

**版本**: 1.0.0  
**最后更新**: 2026-03-01

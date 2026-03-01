# 🏗️ 多 Agent 编排系统 - 完整架构设计

**版本**: 0.2.0  
**日期**: 2026-03-01  
**状态**: 设计完善版

---

## 一、系统目标

构建一个**轻量级、全自动化**的多 Agent 协作系统，能够：

1. ✅ **零人工干预**完成复杂任务
2. ✅ **动态调度**多个专家 Agent 协作
3. ✅ **A2A 通信**实现信息共享和请求协助
4. ✅ **长短期记忆**防止长任务丢失上下文
5. ✅ **自纠错机制**自动发现和修复问题
6. ✅ **专家培训**持续优化 Agent 能力

---

## 二、完整架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户接口层                                │
│                    (CLI / API / Web UI)                          │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Orchestrator 核心                           │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   Gateway   │  │   Planner   │  │  Dispatcher │             │
│  │  任务网关    │  │  任务分解    │  │  任务分发    │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │  Scheduler  │  │   Monitor   │  │  Evaluator  │             │
│  │  Agent 调度  │  │  进度监控    │  │  质量评估    │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Agent Runtime                              │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Agent Pool                            │   │
│  │                                                          │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │   │
│  │  │Researcher│ │  Coder   │ │  Writer  │ │Reviewer  │   │   │
│  │  │ 实例 1,2,3│ │ 实例 1,2  │ │ 实例 1    │ │ 实例 1,2  │   │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │   │
│  │                                                          │   │
│  │  每个实例 = 独立上下文 + 独立会话 + 可并发执行              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                  Backend Adapters                        │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐                │   │
│  │  │Opencode  │ │ClaudeCode│ │DirectLLM │                │   │
│  │  └──────────┘ └──────────┘ └──────────┘                │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      A2A Communication                           │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                    Message Bus                           │   │
│  │                                                          │   │
│  │  模式：Direct(点对点) | Broadcast(广播) | PubSub(订阅)    │   │
│  │  类型：Request(请求) | Response(响应) | Event(事件)       │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                  Protocol Handler                        │   │
│  │  - 请求 - 响应关联 (correlation_id)                       │   │
│  │  - 超时/重试机制                                         │   │
│  │  - 消息路由规则                                          │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Memory System                              │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │  Short-Term │  │  Long-Term  │  │  Shared     │             │
│  │  短期记忆    │  │  长期记忆    │  │  共享黑板    │             │
│  │  (会话级)   │  │  (知识库)   │  │  (任务状态) │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│                                                                  │
│  短期：Agent 会话上下文、工作缓冲区                               │
│  长期：领域知识、最佳实践、历史教训                               │
│  共享：任务进度、Agent 状态、全局变量                            │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Self-Correction                             │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   Checker   │  │   Fixer     │  │  Escalator  │             │
│  │  质量检查    │  │  自动修复    │  │  升级处理    │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│                                                                  │
│  Loop: 执行 → 检查 → [失败] → 修复 → 重试 (最多 3 次) → 升级      │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Training System                             │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   Trainer   │  │  Optimizer  │  │  Evaluator  │             │
│  │  Prompt 优化 │  │  行为调优    │  │  效果评估    │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│                                                                  │
│  从历史任务学习 → 优化 Prompt → 评估效果 → 更新配置              │
└─────────────────────────────────────────────────────────────────┘
```

---

## 三、核心模块详细设计

### 3.1 Agent 调度系统

#### Agent 生命周期管理

```python
class AgentPool:
    """Agent 实例池管理"""
    
    def __init__(self, max_per_type: int = 5, idle_timeout: int = 600):
        self.max_per_type = max_per_type  # 每种专家类型最大实例数
        self.idle_timeout = idle_timeout  # 空闲超时（秒），超时自动销毁
        self.instances: Dict[str, List[AgentInstance]] = {}
    
    async def acquire(self, expert_type: str, task_id: str) -> AgentInstance:
        """
        获取/创建 Agent 实例
        
        策略:
        1. 优先复用同类型空闲实例
        2. 无空闲则创建新实例（不超过上限）
        3. 达到上限则等待或排队
        """
        # 查找空闲实例
        idle = self._find_idle(expert_type)
        if idle:
            return idle
        
        # 创建新实例
        if self._count(expert_type) < self.max_per_type:
            instance = await self._create_instance(expert_type, task_id)
            return instance
        
        # 达到上限，等待
        return await self._wait_for_available(expert_type)
    
    async def release(self, instance: AgentInstance):
        """释放实例（返回池中或销毁）"""
        instance.status = "idle"
        instance.last_used = datetime.now()
        
        # 启动空闲计时器
        asyncio.create_task(self._idle_timer(instance))
    
    async def _idle_timer(self, instance: AgentInstance):
        """空闲超时自动销毁"""
        await asyncio.sleep(self.idle_timeout)
        if instance.status == "idle":
            await self._destroy_instance(instance)
    
    async def _create_instance(self, expert_type: str, task_id: str) -> AgentInstance:
        """创建新 Agent 实例"""
        instance_id = f"{expert_type}_{uuid.uuid4().hex[:8]}"
        
        # 加载专家配置
        config = await self._load_expert_config(expert_type)
        
        # 创建独立上下文
        context = AgentContext(
            task_id=task_id,
            instance_id=instance_id,
            expert_type=expert_type
        )
        
        # 创建运行时
        runtime = self._create_runtime(config.backend)
        
        instance = AgentInstance(
            id=instance_id,
            expert_type=expert_type,
            config=config,
            context=context,
            runtime=runtime,
            status="busy"
        )
        
        # 保存实例状态
        await self._save_instance_state(instance)
        
        return instance
```

#### Agent 实例结构

```python
@dataclass
class AgentInstance:
    """Agent 实例"""
    id: str
    expert_type: str
    config: ExpertConfig
    context: AgentContext
    runtime: AgentRuntime
    status: str  # busy | idle | terminated
    created_at: float = field(default_factory=time.time)
    last_used: float = None
    
    async def execute(self, task: str) -> str:
        """执行任务"""
        self.status = "busy"
        try:
            result = await self.runtime.execute(task, self.context)
            return result
        finally:
            self.status = "idle"
            self.last_used = time.time()
    
    async def send_request(self, target_type: str, request: str, timeout: int = 60) -> str:
        """向其他 Agent 发送请求并等待响应"""
        msg = Message(
            type="request",
            from_agent=self.id,
            to_type=target_type,
            payload={"request": request},
            timeout=timeout
        )
        return await message_bus.request(msg)
    
    async def broadcast(self, event: str, data: dict):
        """广播事件"""
        msg = Message(
            type="event",
            from_agent=self.id,
            to_agent="*",
            payload={"event": event, "data": data}
        )
        await message_bus.broadcast(msg)
```

---

### 3.2 A2A 通信协议

#### 消息类型

```python
class MessageType(Enum):
    DIRECT = "direct"           # 点对点
    BROADCAST = "broadcast"     # 广播
    PUBSUB = "pubsub"           # 发布订阅
    REQUEST = "request"         # 请求
    RESPONSE = "response"       # 响应
    EVENT = "event"             # 事件

@dataclass
class Message:
    id: str = field(default_factory=lambda: f"msg_{uuid.uuid4().hex[:12]}")
    type: MessageType = MessageType.DIRECT
    from_agent: str = None
    to_agent: str = None        # 目标 Agent ID，"*" 表示广播
    to_type: str = None         # 目标专家类型（用于路由）
    payload: dict = field(default_factory=dict)
    correlation_id: str = None  # 请求 - 响应关联
    timeout: int = 60           # 超时时间（秒）
    retry_count: int = 0
    max_retries: int = 3
    timestamp: float = field(default_factory=time.time)
    ttl: int = 3600             # 生存时间
```

#### 通信模式

```python
class MessageBus:
    """消息总线"""
    
    # ========== 点对点通信 ==========
    async def send(self, to_agent: str, message: dict):
        """发送消息到指定 Agent 收件箱"""
        inbox_file = self.bus_dir / "inbox" / f"{to_agent}.jsonl"
        await self._append_to_file(inbox_file, message)
    
    async def receive(self, agent_id: str, timeout: float = 5.0) -> Optional[dict]:
        """从收件箱接收消息"""
        # 轮询收件箱
        pass
    
    # ========== 请求 - 响应模式 ==========
    async def request(self, message: Message) -> str:
        """
        发送请求并等待响应
        
        流程:
        1. 生成 correlation_id
        2. 发送请求消息
        3. 等待响应（轮询）
        4. 超时重试（最多 max_retries 次）
        5. 返回响应或抛出超时异常
        """
        message.correlation_id = f"req_{uuid.uuid4().hex[:12]}"
        
        # 发送请求
        await self.send_to_type(message.to_type, message)
        
        # 等待响应
        response = await self._wait_for_response(
            message.correlation_id,
            timeout=message.timeout
        )
        
        if response is None:
            raise TimeoutError(f"请求超时：{message.correlation_id}")
        
        return response
    
    async def respond(self, request_msg: Message, response_data: str):
        """发送响应"""
        response = Message(
            type=MessageType.RESPONSE,
            from_agent=request_msg.to_agent,
            to_agent=request_msg.from_agent,
            correlation_id=request_msg.correlation_id,
            payload={"response": response_data}
        )
        await self.send(response)
    
    # ========== 广播模式 ==========
    async def broadcast(self, message: Message):
        """广播消息给所有 Agent"""
        message.to_agent = "*"
        broadcast_file = self.bus_dir / "broadcast" / f"{message.id}.json"
        with open(broadcast_file, 'w') as f:
            json.dump(asdict(message), f)
    
    # ========== 发布订阅模式 ==========
    def subscribe(self, topic: str, callback: Callable):
        """订阅主题"""
        if topic not in self.subscriptions:
            self.subscriptions[topic] = []
        self.subscriptions[topic].append(callback)
    
    async def publish(self, topic: str, data: dict):
        """发布消息到主题"""
        message = Message(
            type=MessageType.PUBSUB,
            topic=topic,
            payload=data
        )
        # 写入主题文件
        topic_file = self.bus_dir / "pubsub" / f"{topic}.jsonl"
        await self._append_to_file(topic_file, asdict(message))
        
        # 触发订阅回调
        if topic in self.subscriptions:
            for callback in self.subscriptions[topic]:
                await callback(message)
```

#### 通信示例

```python
# Agent A 请求 Agent B 帮助
async def collaborate_example():
    # 创建 Agent
    agent_a = await pool.acquire("researcher", task_id)
    agent_b = await pool.acquire("coder", task_id)
    
    # Agent A 执行研究任务
    research_result = await agent_a.execute("搜索 AI 行业信息")
    
    # Agent A 请求 Agent B 帮忙处理数据
    analysis = await agent_a.send_request(
        target_type="coder",
        request=f"请分析以下数据：{research_result}",
        timeout=120
    )
    
    # Agent A 广播任务进度
    await agent_a.broadcast("progress", {
        "step": "research_complete",
        "result_length": len(research_result)
    })
```

---

### 3.3 记忆系统设计

#### 三层记忆架构

```
memory/
├── short_term/              # 短期记忆（会话级）
│   ├── agents/
│   │   └── {agent_id}/
│   │       ├── context.json      # 当前对话上下文
│   │       ├── working_buffer.json # 工作缓冲区
│   │       └── scratchpad.md     # 临时笔记
│   └── tasks/
│       └── {task_id}/
│           ├── current_step.json   # 当前步骤信息
│           └── temp_context.md     # 临时上下文
│
├── long_term/               # 长期记忆（持久化）
│   ├── knowledge/           # 领域知识
│   │   ├── ai_industry/
│   │   ├── programming/
│   │   └── writing/
│   ├── best_practices/      # 最佳实践
│   │   ├── task_decomposition.md
│   │   ├── code_review.md
│   │   └── research_methods.md
│   ├── lessons_learned/     # 历史教训
│   │   └── {task_id}_review.md
│   └── embeddings/          # 向量索引（可选）
│       └── chroma_db/
│
└── shared/                  # 共享记忆（任务级）
    ├── {task_id}/
    │   ├── state.json          # 任务状态
    │   ├── plan.json           # 任务计划
    │   ├── blackboard.json     # 共享黑板
    │   ├── artifacts/          # 产出物
    │   │   ├── step_1.md
    │   │   └── step_2.md
    │   └── communication.log   # 通信日志
    └── global/
        ├── agent_registry.json   # Agent 注册表
        └── system_config.json    # 系统配置
```

#### 记忆操作接口

```python
class MemorySystem:
    """记忆系统"""
    
    # ========== 短期记忆 ==========
    async def get_context(self, agent_id: str) -> dict:
        """获取 Agent 当前上下文"""
        context_file = self.short_term / "agents" / agent_id / "context.json"
        return await self._read_json(context_file)
    
    async def update_context(self, agent_id: str, data: dict):
        """更新 Agent 上下文"""
        context_file = self.short_term / "agents" / agent_id / "context.json"
        await self._write_json(context_file, data)
    
    async def append_to_working_buffer(self, agent_id: str, item: dict):
        """追加到工作缓冲区"""
        buffer_file = self.short_term / "agents" / agent_id / "working_buffer.json"
        buffer = await self._read_json(buffer_file) or {"items": []}
        buffer["items"].append(item)
        await self._write_json(buffer_file, buffer)
    
    # ========== 长期记忆 ==========
    async def store_knowledge(self, domain: str, title: str, content: str):
        """存储领域知识"""
        knowledge_file = self.long_term / "knowledge" / domain / f"{title}.md"
        knowledge_file.parent.mkdir(parents=True, exist_ok=True)
        with open(knowledge_file, 'w') as f:
            f.write(f"# {title}\n\n{content}")
        
        # 更新索引
        await self._update_knowledge_index(domain, title)
    
    async def search_knowledge(self, query: str, domain: str = None, top_k: int = 5) -> list:
        """搜索知识"""
        # 简单文本匹配
        results = []
        search_dir = self.long_term / "knowledge" / domain if domain else self.long_term / "knowledge"
        
        for md_file in search_dir.glob("**/*.md"):
            content = md_file.read_text()
            if query.lower() in content.lower():
                results.append({
                    "title": md_file.stem,
                    "file": str(md_file),
                    "preview": content[:200],
                    "score": self._calculate_relevance(query, content)
                })
        
        # 按相关性排序
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]
    
    async def save_lesson_learned(self, task_id: str, lesson: dict):
        """保存历史教训"""
        lesson_file = self.long_term / "lessons_learned" / f"{task_id}_review.md"
        content = f"""# 任务回顾：{task_id}

## 成功经验
{lesson.get('successes', '')}

## 失败教训
{lesson.get('failures', '')}

## 改进建议
{lesson.get('recommendations', '')}
"""
        with open(lesson_file, 'w') as f:
            f.write(content)
    
    # ========== 共享记忆 ==========
    async def write_blackboard(self, task_id: str, key: str, value: any, ttl: int = 3600):
        """写入共享黑板"""
        bb_file = self.shared / task_id / "blackboard.json"
        data = await self._read_json(bb_file) or {}
        data[key] = {
            "value": value,
            "expires_at": time.time() + ttl,
            "written_by": asyncio.current_task().get_name()
        }
        await self._write_json(bb_file, data)
    
    async def read_blackboard(self, task_id: str, key: str) -> Optional[any]:
        """读取共享黑板"""
        bb_file = self.shared / task_id / "blackboard.json"
        data = await self._read_json(bb_file)
        
        if key not in data:
            return None
        
        entry = data[key]
        if entry.get("expires_at", 0) < time.time():
            # 过期
            return None
        
        return entry["value"]
    
    async def save_artifact(self, task_id: str, name: str, content: str):
        """保存任务产出物"""
        artifact_file = self.shared / task_id / "artifacts" / name
        artifact_file.parent.mkdir(parents=True, exist_ok=True)
        with open(artifact_file, 'w') as f:
            f.write(content)
```

#### 长任务上下文保持

```python
class ContextManager:
    """上下文管理器 - 解决长任务丢失上下文问题"""
    
    async def checkpoint(self, task_id: str, step: int, context: dict):
        """
        创建检查点
        
        保存:
        - 当前步骤信息
        - 累积上下文
        - Agent 状态
        """
        checkpoint = {
            "task_id": task_id,
            "step": step,
            "timestamp": time.time(),
            "context_summary": self._summarize_context(context),
            "key_facts": self._extract_key_facts(context),
            "pending_actions": context.get("pending", []),
            "artifacts": context.get("artifacts", [])
        }
        
        # 保存到检查点文件
        checkpoint_file = self.memory_dir / "checkpoints" / task_id / f"step_{step}.json"
        await self._write_json(checkpoint_file, checkpoint)
        
        # 更新任务上下文（累积）
        await self._append_to_task_context(task_id, context)
    
    async def restore(self, task_id: str, step: int = None) -> dict:
        """
        恢复上下文
        
        用于:
        - Agent 重启后恢复
        - 任务中断后继续
        - 新 Agent 接手任务
        """
        # 找到最新检查点
        checkpoint_dir = self.memory_dir / "checkpoints" / task_id
        checkpoints = sorted(checkpoint_dir.glob("step_*.json"))
        
        if not checkpoints:
            return {}
        
        # 加载检查点
        latest = checkpoints[-1] if step is None else checkpoint_dir / f"step_{step}.json"
        checkpoint = await self._read_json(latest)
        
        # 重建上下文
        context = {
            "task_id": task_id,
            "current_step": checkpoint["step"],
            "summary": checkpoint["context_summary"],
            "key_facts": checkpoint["key_facts"],
            "pending": checkpoint["pending_actions"],
            "artifacts": checkpoint["artifacts"]
        }
        
        return context
    
    def _summarize_context(self, context: dict) -> str:
        """上下文摘要（防止无限增长）"""
        # 使用 LLM 生成摘要
        prompt = f"""请总结以下上下文信息，保留关键事实：

{json.dumps(context, indent=2)}

摘要（300 字内）："""
        # ... 调用 LLM
        return summary
    
    def _extract_key_facts(self, context: dict) -> list:
        """提取关键事实"""
        # 使用 LLM 提取
        prompt = f"""从以下上下文中提取关键事实（最多 20 条）：

{json.dumps(context, indent=2)}

关键事实列表："""
        # ... 调用 LLM
        return facts
```

---

### 3.4 自纠错机制

#### 质量检查 Loop

```python
class SelfCorrectionLoop:
    """自纠错循环"""
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self.checker = QualityChecker()
        self.fix_generator = FixGenerator()
    
    async def execute_with_correction(
        self,
        agent: AgentInstance,
        task: str,
        quality_criteria: dict
    ) -> str:
        """
        执行任务并自动纠错
        
        流程:
        执行 → 检查 → [失败] → 生成修复建议 → 重试 → [成功] → 返回
        """
        attempt = 0
        last_result = None
        feedback_history = []
        
        while attempt < self.max_retries:
            # 执行任务
            result = await agent.execute(task)
            last_result = result
            
            # 质量检查
            quality_report = await self.checker.check(result, quality_criteria)
            
            if quality_report.passed:
                # 通过检查，返回结果
                return result
            
            # 记录反馈
            feedback_history.append(quality_report.feedback)
            
            # 生成修复建议
            fix_prompt = await self.fix_generator.generate(
                original_task=task,
                result=result,
                feedback=quality_report.feedback,
                history=feedback_history
            )
            
            # 更新任务（加入修复建议）
            task = f"""{task}

之前执行的问题:
{quality_report.feedback}

请修正上述问题后重新执行。"""
            
            attempt += 1
        
        # 所有重试失败，升级处理
        return await self._escalate(task, last_result, feedback_history)
    
    async def _escalate(self, task: str, last_result: str, feedback: list):
        """升级处理"""
        # 创建升级任务
        escalation_task = {
            "original_task": task,
            "last_result": last_result,
            "feedback": feedback,
            "action": "manual_review_required"
        }
        
        # 保存到升级队列
        await self._save_escalation(escalation_task)
        
        # 返回错误
        raise TaskFailedError(
            f"任务执行失败，已重试{self.max_retries}次",
            details=escalation_task
        )
```

#### 质量检查器

```python
class QualityChecker:
    """质量检查器"""
    
    async def check(self, result: str, criteria: dict) -> QualityReport:
        """
        检查任务结果质量
        
        检查维度:
        1. 完整性 - 是否覆盖所有要求
        2. 准确性 - 事实/逻辑是否正确
        3. 格式 - 是否符合规范
        4. 可执行性 - 代码/命令是否可运行
        """
        issues = []
        
        # 完整性检查
        if "required_elements" in criteria:
            for element in criteria["required_elements"]:
                if element not in result:
                    issues.append(f"缺少必要元素：{element}")
        
        # 准确性检查（使用 LLM）
        accuracy_check = await self._check_accuracy(result, criteria)
        if not accuracy_check["passed"]:
            issues.extend(accuracy_check["issues"])
        
        # 格式检查
        if "format" in criteria:
            format_check = await self._check_format(result, criteria["format"])
            if not format_check["passed"]:
                issues.append(f"格式不符合要求：{format_check['message']}")
        
        # 可执行性检查（代码任务）
        if criteria.get("executable", False):
            exec_check = await self._check_executable(result)
            if not exec_check["passed"]:
                issues.append(f"代码无法执行：{exec_check['error']}")
        
        return QualityReport(
            passed=len(issues) == 0,
            issues=issues,
            feedback="\n".join(issues)
        )
```

---

### 3.5 培训系统

#### Agent 培训流程

```python
class AgentTrainer:
    """Agent 培训系统"""
    
    async def optimize_prompt(self, expert_type: str, task_history: list) -> PromptOptimization:
        """
        基于历史任务优化 Prompt
        
        流程:
        1. 分析成功/失败任务
        2. 识别有效/无效模式
        3. 生成优化后的 Prompt
        4. A/B 测试验证
        """
        # 分析历史任务
        successes = [t for t in task_history if t["success"]]
        failures = [t for t in task_history if not t["success"]]
        
        # 提取模式
        success_patterns = await self._extract_patterns(successes)
        failure_patterns = await self._extract_patterns(failures)
        
        # 生成优化建议
        current_prompt = await self._load_current_prompt(expert_type)
        optimized_prompt = await self._generate_optimization(
            current_prompt,
            success_patterns,
            failure_patterns
        )
        
        return PromptOptimization(
            original_prompt=current_prompt,
            optimized_prompt=optimized_prompt,
            changes=self._describe_changes(current_prompt, optimized_prompt)
        )
    
    async def train_new_expert(
        self,
        expert_type: str,
        examples: list,
        base_prompt: str
    ) -> ExpertConfig:
        """
        培训新专家类型
        
        参数:
        - expert_type: 专家类型名称
        - examples: 示例任务及结果
        - base_prompt: 基础 Prompt
        
        输出:
        - 优化后的专家配置
        """
        # 从示例学习
        learned_patterns = await self._learn_from_examples(examples)
        
        # 生成专家配置
        config = ExpertConfig(
            name=expert_type,
            prompt=self._enhance_prompt(base_prompt, learned_patterns),
            capabilities=learned_patterns["capabilities"],
            constraints=learned_patterns["constraints"]
        )
        
        # 保存配置
        await self._save_expert_config(expert_type, config)
        
        return config
    
    async def evaluate_agent(self, agent_id: str, test_tasks: list) -> EvaluationReport:
        """评估 Agent 表现"""
        results = []
        
        for task in test_tasks:
            result = await self._run_agent_task(agent_id, task)
            quality = await self._evaluate_result(result, task["expected"])
            results.append({
                "task": task["description"],
                "passed": quality["passed"],
                "score": quality["score"],
                "feedback": quality["feedback"]
            })
        
        # 生成评估报告
        report = EvaluationReport(
            agent_id=agent_id,
            total_tasks=len(test_tasks),
            passed_tasks=sum(1 for r in results if r["passed"]),
            average_score=sum(r["score"] for r in results) / len(results),
            detailed_results=results
        )
        
        return report
```

---

## 四、完整执行流程

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. 用户提交任务                                                  │
│    POST /tasks {description: "研究 AI 行业趋势"}                   │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. Gateway 创建任务记录                                          │
│    - 生成 task_id                                                │
│    - 初始化任务状态                                              │
│    - 保存到 memory/tasks/{task_id}/state.json                   │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. Planner 分解任务                                              │
│    - 调用 LLM 生成步骤列表                                        │
│    - 输出：[{expert, task, output}, ...]                        │
│    - 保存到 memory/tasks/{task_id}/plan.json                    │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. Scheduler 分配 Agent                                          │
│    - 为每个步骤创建/获取 Agent 实例                                 │
│    - 建立任务 -Agent 映射                                          │
│    - 更新共享黑板                                                │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. 执行 Loop（每个步骤）                                         │
│                                                                  │
│    for step in plan:                                             │
│        agent = pool.acquire(step.expert)                         │
│                                                                  │
│        # 自纠错执行                                              │
│        result = await correction_loop.execute(                   │
│            agent,                                                │
│            step.task,                                            │
│            quality_criteria                                      │
│        )                                                         │
│                                                                  │
│        # 保存结果                                                │
│        await memory.save_artifact(task_id, step.output, result)  │
│                                                                  │
│        # 创建检查点                                              │
│        await context_manager.checkpoint(task_id, step, result)   │
│                                                                  │
│        # Agent 间通信（如需要）                                   │
│        if step.needs_collaboration:                              │
│            await agent.send_request(other_type, request)         │
│                                                                  │
│        pool.release(agent)                                       │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. Monitor 监控进度                                              │
│    - 轮询任务状态                                                │
│    - 检测超时/异常                                               │
│    - 发送进度通知                                                │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 7. 聚合结果                                                      │
│    - 收集所有步骤产出                                            │
│    - 生成最终报告                                                │
│    - 保存到 memory/tasks/{task_id}/result.md                    │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│ 8. 任务完成                                                      │
│    - 更新任务状态为 completed                                    │
│    - 保存经验教训到长期记忆                                       │
│    - 返回结果给用户                                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## 五、依赖

```txt
# requirements.txt
httpx>=0.25.0      # HTTP 客户端
pyyaml>=6.0        # YAML 配置
# 可选：
# chromadb>=0.4.0  # 向量检索（长期记忆）
```

---

## 六、关键设计决策总结

| 决策 | 选择 | 理由 |
|------|------|------|
| **Agent 实例** | 动态创建 + 池化复用 | 平衡性能和资源 |
| **通信方式** | 文件队列 + 请求 - 响应 | 零依赖，易调试 |
| **记忆分层** | 短期/长期/共享 | 支持长任务，防止上下文丢失 |
| **自纠错** | 检查→修复→重试 Loop | 提高成功率 |
| **培训系统** | 从历史学习 + Prompt 优化 | 持续改进 |
| **后端抽象** | 可插拔适配器 | 灵活切换 Opencode/ClaudeCode/Direct |

---

## 七、下一步

架构设计完成，接下来可以：

1. **实现核心代码** - Orchestrator + Agent + Memory
2. **深入某个模块** - A2A 协议/记忆系统/自纠错
3. **设计 API 接口** - REST/CLI 规范

---

*版本*: 0.2.0  
*最后更新*: 2026-03-01  
*作者*: QQ 糖 🦞

# 多 Agent 系统 - 架构图和流程图

**版本**: 1.0.0  
**日期**: 2026-03-01  
**工具**: Mermaid

---

## 📐 系统架构图

### 1. 整体架构

```mermaid
graph TB
    subgraph "用户接口层"
        CLI[CLI 命令行]
        API[Python API]
        WEB[Web UI<br/>可选]
    end
    
    subgraph "编排层 - Orchestrator"
        Gateway[任务网关]
        Planner[任务分解器]
        Scheduler[Agent 调度器]
        Monitor[执行监控]
    end
    
    subgraph "Agent 层"
        subgraph "Agent 池"
            Agent1[Researcher<br/>研究专家]
            Agent2[Coder<br/>编程专家]
            Agent3[Writer<br/>写作专家]
            Agent4[Reviewer<br/>审核专家]
            Agent5[Dynamic<br/>动态专家]
        end
        
        subgraph "后端适配器"
            DirectLLM[Direct LLM API]
            Opencode[Opencode CLI<br/>备用]
        end
    end
    
    subgraph "协作层"
        A2A[A2A 协作中心]
        MsgBus[消息总线]
        Collab[协作会话管理]
    end
    
    subgraph "记忆层"
        STM[短期记忆<br/>会话级]
        MTM[中期记忆<br/>任务级]
        LTM[长期记忆<br/>知识库]
        CM[上下文管理<br/>快照/共享]
    end
    
    subgraph "支撑系统"
        SC[自纠错 Loop]
        Log[日志系统]
        Cfg[配置管理]
    end
    
    CLI --> Gateway
    API --> Gateway
    WEB --> Gateway
    
    Gateway --> Planner
    Planner --> Scheduler
    Scheduler --> Monitor
    
    Monitor --> Agent1
    Monitor --> Agent2
    Monitor --> Agent3
    Monitor --> Agent4
    Monitor --> Agent5
    
    Agent1 --> DirectLLM
    Agent2 --> DirectLLM
    Agent3 --> DirectLLM
    Agent4 --> DirectLLM
    Agent5 --> DirectLLM
    
    Monitor <--> A2A
    A2A --> MsgBus
    A2A --> Collab
    
    Monitor <--> STM
    Monitor <--> MTM
    Monitor <--> LTM
    Monitor <--> CM
    
    Monitor <--> SC
    Monitor --> Log
    Monitor --> Cfg
    
    style Gateway fill:#e1f5ff
    style Planner fill:#e1f5ff
    style Scheduler fill:#e1f5ff
    style Monitor fill:#e1f5ff
    style Agent1 fill:#fff4e1
    style Agent2 fill:#fff4e1
    style Agent3 fill:#fff4e1
    style Agent4 fill:#fff4e1
    style Agent5 fill:#fff4e1
    style DirectLLM fill:#e8f5e9
    style A2A fill:#fce4ec
    style STM fill:#f3e5f5
    style MTM fill:#f3e5f5
    style LTM fill:#f3e5f5
    style CM fill:#f3e5f5
```

---

### 2. 核心模块关系图

```mermaid
graph LR
    subgraph "核心模块"
        Orch[Orchestrator<br/>任务编排器]
        Agent[Agent<br/>运行时]
        Mem[Memory<br/>记忆系统]
        Ctx[Context<br/>上下文管理]
        Collab[A2A<br/>协作中心]
        SC[SelfCorrection<br/>自纠错]
        Factory[DynamicFactory<br/>动态工厂]
    end
    
    subgraph "外部依赖"
        LLM[LLM API<br/>阿里云百炼]
        FS[文件系统]
        CFG[配置文件]
    end
    
    Orch --> Agent
    Orch --> Mem
    Orch --> Ctx
    Orch --> Collab
    Orch --> SC
    Orch --> Factory
    
    Agent --> LLM
    Agent --> Ctx
    
    Mem --> FS
    Ctx --> FS
    Collab --> Mem
    Factory --> LLM
    SC --> Agent
    
    Orch --> CFG
    Agent --> CFG
    
    style Orch fill:#e1f5ff,stroke:#01579b,stroke-width:3px
    style Agent fill:#fff4e1,stroke:#e65100,stroke-width:2px
    style Mem fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    style Ctx fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style Collab fill:#fce4ec,stroke:#c2185b,stroke-width:2px
    style SC fill:#ffebee,stroke:#c62828,stroke-width:2px
    style Factory fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
    style LLM fill:#f1f8e9,stroke:#558b2f,stroke-width:2px
```

---

## 🔄 核心流程图

### 3. 任务执行流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Orch as Orchestrator
    participant Plan as Planner
    participant Sched as Scheduler
    participant Agent as Agent
    participant Mem as Memory
    participant SC as SelfCorrection
    participant LLM as LLM API
    
    User->>Orch: submit_task(描述)
    Orch->>Orch: 创建任务 ID
    Orch->>Plan: plan_task(task_id)
    Plan->>LLM: 分解任务
    LLM-->>Plan: 返回步骤列表
    Plan-->>Orch: TaskPlan
    
    loop 执行每个步骤
        Orch->>Sched: acquire_agent(expert_type)
        Sched->>Agent: 创建/复用 Agent
        Sched-->>Orch: Agent 实例
        
        Orch->>Agent: execute(task, context)
        Agent->>LLM: 调用 API
        
        alt 执行成功
            LLM-->>Agent: 结果
            Agent-->>Orch: ExecutionResult(success)
            Orch->>Mem: save_result(step_result)
            Orch->>Mem: create_snapshot(context)
        else 执行失败
            LLM-->>Agent: 错误
            Agent->>SC: handle_error(error)
            SC->>SC: 分类错误
            SC->>SC: 重试/调整
            
            alt 重试成功
                SC-->>Orch: ExecutionResult(success)
            else 重试失败
                SC-->>Orch: ExecutionResult(failed)
            end
        end
        
        Orch->>Sched: release_agent(agent)
    end
    
    Orch-->>User: 最终结果
```

---

### 4. 上下文管理流程

```mermaid
flowchart TD
    Start[任务开始] --> CreateCtx{创建上下文}
    CreateCtx -->|新任务 | NewCtx[PrioritizedContext]
    CreateCtx -->|恢复任务 | Restore[从快照恢复]
    
    NewCtx --> Exec[执行步骤]
    Restore --> Exec
    
    Exec --> UpdateCtx[更新上下文]
    UpdateCtx --> AddInfo[添加信息到对应优先级]
    AddInfo --> CheckStep{步骤数%2==0?}
    
    CheckStep -->|是 | CreateSnap[创建快照]
    CheckStep -->|否 | NextStep{还有步骤？}
    
    CreateSnap --> SaveSnap[保存到文件]
    SaveSnap --> NextStep
    
    NextStep -->|是 | Exec
    NextStep -->|否 | Compress{需要压缩？}
    
    Compress -->|是 | LLMCompress[LLM 生成摘要]
    Compress -->|否 | FinalSnap[创建最终快照]
    
    LLMCompress --> UpdateKeyFacts[更新关键事实]
    UpdateKeyFacts --> FinalSnap
    
    FinalSnap --> End[任务完成]
    
    style Start fill:#e1f5ff
    style End fill:#e8f5e9
    style CreateSnap fill:#fff4e1
    style FinalSnap fill:#fff4e1
    style LLMCompress fill:#f3e5f5
```

---

### 5. 快照恢复流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Orch as Orchestrator
    participant CM as ContextManager
    participant FS as 文件系统
    
    User->>Orch: resume_task(task_id)
    Orch->>CM: restore_from_snapshot(task_id)
    
    CM->>FS: list_snapshots(task_id)
    FS-->>CM: 快照索引列表
    
    CM->>CM: 找最新快照
    
    alt 找到快照
        CM->>FS: 读取快照文件
        FS-->>CM: 快照数据
        
        CM->>CM: 检查是否过期
        
        alt 未过期
            CM->>CM: 重建 PrioritizedContext
            CM-->>Orch: context
            
            Orch->>Orch: 从 snapshot.step_index+1 继续
            Orch-->>User: 执行结果
        else 已过期
            CM-->>Orch: None
            Orch->>User: 错误：快照已过期
        end
    else 未找到
        CM-->>Orch: None
        Orch->>User: 错误：无快照
    end
```

---

### 6. 跨任务共享流程

```mermaid
flowchart LR
    subgraph "任务 1"
        T1[执行任务]
        T1Upd[更新全局上下文]
    end
    
    subgraph "全局上下文"
        GC[global_context]
        UC[user_contexts]
        PC[project_contexts]
    end
    
    subgraph "任务 2"
        T2Share[共享到任务]
        T2Exec[执行任务]
    end
    
    T1 --> T1Upd
    T1Upd -->|update_global_context| GC
    T1Upd -->|update_user_context| UC
    T1Upd -->|update_project_context| PC
    
    GC --> T2Share
    UC --> T2Share
    PC --> T2Share
    
    T2Share -->|share_to_task| T2Ctx[新任务上下文]
    T2Ctx --> T2Exec
    
    style GC fill:#f3e5f5
    style UC fill:#f3e5f5
    style PC fill:#f3e5f5
    style T1Upd fill:#e1f5ff
    style T2Share fill:#e8f5e9
```

---

### 7. A2A 协作流程

```mermaid
sequenceDiagram
    participant AgentA as Agent A<br/>(Initiator)
    participant Hub as A2A Hub
    participant AgentB as Agent B<br/>(Participant)
    participant AgentC as Agent C<br/>(Participant)
    
    AgentA->>AgentA: 分析任务
    AgentA->>AgentA: 识别需要的专家
    
    AgentA->>Hub: request_collaboration<br/>(to_expert_type="researcher")
    Hub->>Hub: 创建协作会话
    Hub->>AgentB: 协作请求消息
    Hub->>AgentC: 协作请求消息
    
    AgentB->>AgentB: 评估请求
    AgentB->>Hub: respond(accept=true)
    
    AgentC->>AgentC: 评估请求
    AgentC->>Hub: respond(accept=false)
    
    Hub->>AgentA: 等待响应
    
    AgentA->>Hub: delegate_task<br/>(to_agent=AgentB)
    Hub->>AgentB: 任务委托消息
    
    AgentB->>AgentB: 执行分配任务
    AgentB->>Hub: share_information<br/>(执行结果)
    Hub->>AgentA: 信息共享消息
    
    AgentA->>AgentA: 汇总所有结果
    AgentA-->>User: 最终结果
```

---

### 8. 动态 Agent 创建流程

```mermaid
flowchart TD
    Start[需要新专家类型] --> Define[定义专家]
    Define --> Name[名称/描述/能力]
    
    Name --> GenPrompt[LLM 生成 Prompt]
    GenPrompt --> Validate{能力验证}
    
    Validate -->|失败 | FixPrompt[调整 Prompt]
    FixPrompt --> Validate
    
    Validate -->|成功 | CreateDef[创建 ExpertDefinition]
    CreateDef --> SaveExpert[保存到文件]
    SaveExpert --> UpdateIndex[更新专家索引]
    
    UpdateIndex --> CreateAgent[创建 Agent 实例]
    CreateAgent --> Execute[执行任务]
    Execute --> End[完成]
    
    style Start fill:#e1f5ff
    style End fill:#e8f5e9
    style GenPrompt fill:#f3e5f5
    style Validate fill:#fff4e1
    style CreateAgent fill:#ffebee
```

---

### 9. 自纠错 Loop 流程

```mermaid
flowchart TD
    Start[执行任务] --> Exec[Agent 执行]
    Exec --> Check{质量检查}
    
    Check -->|通过 | Success[返回结果]
    
    Check -->|失败 | Classify[错误分类]
    Classify --> Retriable{可重试？}
    
    Retriable -->|是 | RetryCount{重试次数<br/>上限？}
    Retriable -->|否 | Escalate[升级处理]
    
    RetryCount -->|未达上限 | Wait[指数退避等待]
    Wait --> Adjust[调整任务描述]
    Adjust --> Exec
    
    RetryCount -->|已达上限 | Escalate
    
    Escalate --> ChangeExpert[更换专家类型]
    ChangeExpert --> RetryFinal[最终重试]
    
    RetryFinal --> FinalCheck{成功？}
    FinalCheck -->|是 | Success
    FinalCheck -->|否 | Partial[返回部分结果]
    
    style Start fill:#e1f5ff
    style Success fill:#e8f5e9
    style Escalate fill:#ffebee
    style Partial fill:#fff4e1
```

---

### 10. 数据流图

```mermaid
flowchart TB
    subgraph "输入"
        TaskDesc[任务描述]
        Context[初始上下文]
        Config[配置文件]
    end
    
    subgraph "处理"
        Parse[任务解析]
        Decompose[任务分解]
        Schedule[Agent 调度]
        Execute[任务执行]
        Monitor[执行监控]
        Correct[自纠错]
    end
    
    subgraph "存储"
        TaskState[任务状态]
        Snapshots[上下文快照]
        Results[执行结果]
        Knowledge[知识库]
        Logs[执行日志]
    end
    
    subgraph "输出"
        FinalResult[最终结果]
        Metrics[执行指标]
        Alerts[告警通知]
    end
    
    TaskDesc --> Parse
    Context --> Parse
    Config --> Parse
    
    Parse --> Decompose
    Decompose --> Schedule
    Schedule --> Execute
    Execute --> Monitor
    Monitor --> Correct
    Correct --> Execute
    
    Execute --> TaskState
    Execute --> Snapshots
    Execute --> Results
    Monitor --> Logs
    
    Results --> FinalResult
    Monitor --> Metrics
    Monitor --> Alerts
    
    style TaskDesc fill:#e1f5ff
    style FinalResult fill:#e8f5e9
    style Execute fill:#fff4e1
    style Snapshots fill:#f3e5f5
```

---

## 📊 状态图

### 11. Agent 状态机

```mermaid
stateDiagram-v2
    [*] --> CREATING: 创建请求
    
    CREATING --> IDLE: 初始化成功
    CREATING --> TERMINATED: 初始化失败
    
    IDLE --> BUSY: acquire()
    IDLE --> TERMINATED: 超时/销毁
    
    BUSY --> IDLE: release()
    BUSY --> UNHEALTHY: 健康检查失败
    
    UNHEALTHY --> IDLE: 恢复成功
    UNHEALTHY --> TERMINATED: 恢复失败
    
    TERMINATED --> [*]
    
    note right of IDLE
        空闲状态
        可被分配任务
    end note
    
    note right of BUSY
        执行任务中
        不可复用
    end note
    
    note right of UNHEALTHY
        错误率过高
        响应过慢
    end note
    
    note right of TERMINATED
        资源已释放
        不可恢复
    end note
```

---

### 12. 任务状态机

```mermaid
stateDiagram-v2
    [*] --> PENDING: submit_task()
    
    PENDING --> RUNNING: 开始执行
    PENDING --> CANCELLED: 用户取消
    
    RUNNING --> COMPLETED: 所有步骤完成
    RUNNING --> FAILED: 步骤失败
    RUNNING --> CANCELLED: 用户取消
    
    FAILED --> RUNNING: 恢复执行
    FAILED --> [*]: 放弃
    
    COMPLETED --> [*]
    CANCELLED --> [*]
    
    note right of PENDING
        等待执行
        已创建任务记录
    end note
    
    note right of RUNNING
        正在执行
        可能创建快照
    end note
    
    note right of FAILED
        执行失败
        可从快照恢复
    end note
    
    note right of COMPLETED
        任务完成
        结果已保存
    end note
```

---

## 🏗️ 部署架构图

### 13. 单节点部署

```mermaid
graph TB
    subgraph "用户设备"
        User[用户]
        CLI[CLI 工具]
    end
    
    subgraph "服务器节点"
        subgraph "多 Agent 系统"
            App[应用层<br/>Orchestrator+Agents]
            Mem[记忆层<br/>文件系统]
            Cfg[配置层<br/>YAML 配置]
        end
        
        subgraph "外部服务"
            LLM[LLM API<br/>阿里云百炼]
        end
    end
    
    User --> CLI
    CLI --> App
    App --> Mem
    App --> Cfg
    App --> LLM
    
    style App fill:#e1f5ff
    style Mem fill:#f3e5f5
    style Cfg fill:#fff4e1
    style LLM fill:#e8f5e9
```

---

### 14. 扩展架构 (未来)

```mermaid
graph TB
    subgraph "负载均衡"
        LB[负载均衡器]
    end
    
    subgraph "应用层 - 多实例"
        App1[Orchestrator 1]
        App2[Orchestrator 2]
        App3[Orchestrator 3]
    end
    
    subgraph "共享存储"
        Redis[Redis<br/>消息队列/缓存]
        NFS[共享文件系统<br/>记忆数据]
    end
    
    subgraph "外部服务"
        LLM[LLM API 集群]
        Monitor[监控服务]
    end
    
    LB --> App1
    LB --> App2
    LB --> App3
    
    App1 --> Redis
    App2 --> Redis
    App3 --> Redis
    
    App1 --> NFS
    App2 --> NFS
    App3 --> NFS
    
    App1 --> LLM
    App2 --> LLM
    App3 --> LLM
    
    App1 --> Monitor
    App2 --> Monitor
    App3 --> Monitor
    
    style LB fill:#ffebee
    style App1 fill:#e1f5ff
    style App2 fill:#e1f5ff
    style App3 fill:#e1f5ff
    style Redis fill:#f3e5f5
    style NFS fill:#f3e5f5
```

---

**文档结束**

---

**版本**: 1.0.0  
**日期**: 2026-03-01  
**工具**: Mermaid JS

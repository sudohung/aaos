"""
A2A 协作增强模块

支持 Agent 间自主通信和协作
"""

import asyncio
import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field, asdict
from enum import Enum

from .agent import AutoGenAgent as Agent, AgentContext, ExecutionResult
from .dynamic_factory import DynamicAgentFactory


class MessageType(Enum):
    """消息类型"""
    DIRECT = "direct"              # 点对点
    BROADCAST = "broadcast"        # 广播
    COLLABORATION_REQUEST = "collaboration_request"     # 协作请求
    COLLABORATION_RESPONSE = "collaboration_response"   # 协作响应
    TASK_DELEGATION = "task_delegation"                 # 任务委托
    INFORMATION_SHARE = "information_share"             # 信息共享


class CollaborationStatus(Enum):
    """协作状态"""
    PENDING = "pending"      # 待响应
    ACCEPTED = "accepted"    # 已接受
    REJECTED = "rejected"    # 已拒绝
    COUNTER_OFFER = "counter_offer"  # 反提议
    COMPLETED = "completed"  # 已完成
    CANCELLED = "cancelled"  # 已取消


@dataclass
class CollaborationMessage:
    """协作消息"""
    id: str = field(default_factory=lambda: f"msg_{uuid.uuid4().hex[:12]}")
    type: MessageType = MessageType.DIRECT
    from_agent: str = ""
    to_agent: str = ""  # 目标 Agent ID，"*" 表示广播
    to_expert_type: str = ""  # 目标专家类型
    subject: str = ""
    content: str = ""
    
    # 协作相关
    collaboration_type: Optional[str] = None  # request | accept | reject | counter_offer
    collaboration_id: Optional[str] = None  # 协作会话 ID
    collaboration_status: CollaborationStatus = CollaborationStatus.PENDING
    
    # 任务分工
    division_of_work: Optional[Dict[str, str]] = None
    
    # 时间和承诺
    time_commitment: int = 300  # 秒
    deadline: Optional[float] = None
    
    # 元数据
    timestamp: float = field(default_factory=datetime.now().timestamp)
    ttl: int = 3600  # 生存时间
    correlation_id: Optional[str] = None  # 请求 - 响应关联
    
    # 附件
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        data = asdict(self)
        data['collaboration_status'] = self.collaboration_status.value
        data['type'] = self.type.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'CollaborationMessage':
        """从字典创建"""
        if 'collaboration_status' in data:
            data['collaboration_status'] = CollaborationStatus(data['collaboration_status'])
        if 'type' in data:
            data['type'] = MessageType(data['type'])
        return cls(**data)


@dataclass
class CollaborationSession:
    """协作会话"""
    id: str
    initiator: str  # 发起者
    participants: List[str]  # 参与者
    task_description: str
    status: CollaborationStatus = CollaborationStatus.PENDING
    division_of_work: Dict[str, str] = field(default_factory=dict)
    results: Dict[str, str] = field(default_factory=dict)
    created_at: float = field(default_factory=datetime.now().timestamp)
    updated_at: float = field(default_factory=datetime.now().timestamp)


class A2ACollaborationHub:
    """A2A 协作中心"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = Path(workspace_dir) or Path("/home/hung/.openclaw/workspace")
        self.message_queue_dir = self.workspace_dir / "multi-agent-system" / "memory" / "messages"
        self.collaboration_dir = self.workspace_dir / "multi-agent-system" / "memory" / "collaborations"
        
        for d in [self.message_queue_dir, self.collaboration_dir]:
            d.mkdir(parents=True, exist_ok=True)
        
        # 协作会话管理
        self.sessions: Dict[str, CollaborationSession] = {}
        
        # Agent 工厂
        self.agent_factory = DynamicAgentFactory(str(self.workspace_dir))
        
        # 消息订阅
        self.subscriptions: Dict[str, List[callable]] = {}
        
        # 加载现有会话
        self._load_collaborations()
    
    def _load_collaborations(self):
        """加载现有协作会话"""
        for session_file in self.collaboration_dir.glob("*.json"):
            try:
                with open(session_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    session = CollaborationSession(**data)
                    if session.status in [CollaborationStatus.PENDING, CollaborationStatus.ACCEPTED]:
                        self.sessions[session.id] = session
            except Exception as e:
                print(f"⚠️ 加载协作会话 {session_file} 失败：{e}")
    
    async def send_message(self, message: CollaborationMessage) -> bool:
        """发送消息"""
        # 写入消息队列
        inbox_file = self.message_queue_dir / f"{message.to_agent}.jsonl"
        
        with open(inbox_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(message.to_dict(), ensure_ascii=False) + "\n")
        
        # 触发订阅回调
        if message.to_expert_type in self.subscriptions:
            for callback in self.subscriptions[message.to_expert_type]:
                await callback(message)
        
        return True
    
    async def receive_messages(
        self,
        agent_id: str,
        timeout: float = 5.0
    ) -> List[CollaborationMessage]:
        """接收消息"""
        import time
        inbox_file = self.message_queue_dir / f"{agent_id}.jsonl"
        
        messages = []
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if inbox_file.exists():
                with open(inbox_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                if lines:
                    for line in lines:
                        try:
                            data = json.loads(line.strip())
                            msg = CollaborationMessage.from_dict(data)
                            messages.append(msg)
                        except:
                            continue
                    
                    # 清空收件箱
                    with open(inbox_file, 'w', encoding='utf-8') as f:
                        pass
                    
                    return messages
            
            await asyncio.sleep(0.1)
        
        return messages
    
    async def request_collaboration(
        self,
        from_agent: str,
        to_expert_type: str,
        task_description: str,
        required_capabilities: List[str] = None,
        time_commitment: int = 300
    ) -> str:
        """
        请求协作
        
        参数:
            from_agent: 发起者 Agent ID
            to_expert_type: 目标专家类型
            task_description: 任务描述
            required_capabilities: 所需能力
            time_commitment: 时间承诺（秒）
        
        返回:
            str: 协作会话 ID
        """
        # 创建协作会话
        session_id = f"collab_{uuid.uuid4().hex[:12]}"
        
        session = CollaborationSession(
            id=session_id,
            initiator=from_agent,
            participants=[from_agent],
            task_description=task_description
        )
        
        self.sessions[session_id] = session
        
        # 构建协作请求消息
        message = CollaborationMessage(
            type=MessageType.COLLABORATION_REQUEST,
            from_agent=from_agent,
            to_expert_type=to_expert_type,
            to_agent="*",  # 广播给该类型的所有 Agent
            subject=f"协作请求：{task_description[:50]}",
            content=f"""
## 协作请求

**任务描述**: {task_description}
{f'**所需能力**: {", ".join(required_capabilities)}' if required_capabilities else ''}
**时间承诺**: {time_commitment}秒

请确认是否接受此协作请求。
""",
            collaboration_type="request",
            collaboration_id=session_id,
            collaboration_status=CollaborationStatus.PENDING,
            time_commitment=time_commitment,
            deadline=datetime.now().timestamp() + time_commitment
        )
        
        # 发送请求
        await self.send_message(message)
        
        print(f"📤 协作请求已发送：{session_id}")
        print(f"   目标专家：{to_expert_type}")
        print(f"   任务：{task_description[:50]}...")
        
        return session_id
    
    async def respond_to_collaboration(
        self,
        session_id: str,
        from_agent: str,
        accept: bool,
        counter_proposal: str = None
    ) -> bool:
        """
        响应协作请求
        
        参数:
            session_id: 协作会话 ID
            from_agent: 响应者 Agent ID
            accept: 是否接受
            counter_proposal: 反提议（可选）
        """
        if session_id not in self.sessions:
            return False
        
        session = self.sessions[session_id]
        
        # 更新会话
        if accept:
            session.status = CollaborationStatus.ACCEPTED
            session.participants.append(from_agent)
        else:
            session.status = CollaborationStatus.REJECTED
        
        session.updated_at = datetime.now().timestamp()
        
        # 构建响应消息
        status = CollaborationStatus.ACCEPTED if accept else CollaborationStatus.REJECTED
        message = CollaborationMessage(
            type=MessageType.COLLABORATION_RESPONSE,
            from_agent=from_agent,
            to_agent=session.initiator,
            subject=f"协作响应：{session.task_description[:50]}",
            content=f"{'接受' if accept else '拒绝'}协作请求" + (f"\n\n反提议：{counter_proposal}" if counter_proposal else ""),
            collaboration_type="response",
            collaboration_id=session_id,
            collaboration_status=status
        )
        
        await self.send_message(message)
        
        # 保存会话
        await self._save_session(session)
        
        print(f"📥 协作响应已发送：{'接受' if accept else '拒绝'}")
        
        return True
    
    async def delegate_task(
        self,
        session_id: str,
        to_agent: str,
        task_description: str,
        division: str
    ) -> bool:
        """
        委托任务
        
        参数:
            session_id: 协作会话 ID
            to_agent: 被委托者
            task_description: 任务描述
            division: 分工说明
        """
        if session_id not in self.sessions:
            return False
        
        session = self.sessions[session_id]
        
        # 更新分工
        session.division_of_work[to_agent] = division
        session.updated_at = datetime.now().timestamp()
        
        # 构建委托消息
        message = CollaborationMessage(
            type=MessageType.TASK_DELEGATION,
            from_agent=session.initiator,
            to_agent=to_agent,
            subject=f"任务委托：{task_description[:50]}",
            content=f"""
## 任务委托

**协作会话**: {session_id}
**任务描述**: {task_description}
**你的分工**: {division}

请执行分配的任务。
""",
            collaboration_id=session_id,
            division_of_work={to_agent: division}
        )
        
        await self.send_message(message)
        await self._save_session(session)
        
        print(f"📤 任务已委托：{to_agent}")
        
        return True
    
    async def share_information(
        self,
        from_agent: str,
        to_agents: List[str],
        information: str,
        context: str = None
    ) -> bool:
        """
        共享信息
        
        参数:
            from_agent: 分享者
            to_agents: 接收者列表
            information: 信息内容
            context: 上下文
        """
        message = CollaborationMessage(
            type=MessageType.INFORMATION_SHARE,
            from_agent=from_agent,
            to_agent="*",  # 广播
            subject="信息共享",
            content=f"""
## 信息共享

{information}

{f'**上下文**: {context}' if context else ''}
"""
        )
        
        # 发送给指定 Agent
        for to_agent in to_agents:
            msg_copy = CollaborationMessage(**message.to_dict())
            msg_copy.to_agent = to_agent
            await self.send_message(msg_copy)
        
        print(f"📤 信息已共享给 {len(to_agents)} 个 Agent")
        
        return True
    
    async def wait_for_responses(
        self,
        session_id: str,
        timeout: float = 60.0
    ) -> List[CollaborationMessage]:
        """等待响应"""
        import time
        start_time = time.time()
        responses = []
        
        while time.time() - start_time < timeout:
            messages = await self.receive_messages(session_id, timeout=1.0)
            for msg in messages:
                if msg.collaboration_id == session_id:
                    responses.append(msg)
            
            # 检查是否所有参与者都响应了
            if session_id in self.sessions:
                session = self.sessions[session_id]
                if session.status == CollaborationStatus.ACCEPTED:
                    break
            
            await asyncio.sleep(0.5)
        
        return responses
    
    async def _save_session(self, session: CollaborationSession):
        """保存协作会话"""
        session_file = self.collaboration_dir / f"{session.id}.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(session), f, indent=2, ensure_ascii=False)
    
    def subscribe(self, expert_type: str, callback: callable):
        """订阅特定专家类型的消息"""
        if expert_type not in self.subscriptions:
            self.subscriptions[expert_type] = []
        self.subscriptions[expert_type].append(callback)
    
    def get_session(self, session_id: str) -> Optional[CollaborationSession]:
        """获取协作会话"""
        return self.sessions.get(session_id)
    
    def list_active_sessions(self) -> List[CollaborationSession]:
        """列出活跃的协作会话"""
        return [
            session for session in self.sessions.values()
            if session.status in [CollaborationStatus.PENDING, CollaborationStatus.ACCEPTED]
        ]


# ========== 自主 Agent 基类 ==========

class AutonomousAgent(Agent):
    """自主 Agent 基类"""
    
    def __init__(self, config, workspace_dir=None):
        super().__init__(config, workspace_dir)
        self.collaboration_hub = A2ACollaborationHub(workspace_dir)
        self.agent_factory = DynamicAgentFactory(workspace_dir)
    
    async def collaborate(
        self,
        task: str,
        required_expertise: List[str] = None
    ) -> Dict[str, str]:
        """
        自主发起协作
        
        参数:
            task: 任务描述
            required_expertise: 需要的专家类型列表
        
        返回:
            Dict[Agent ID, 执行结果]
        """
        print(f"\n🤝 发起协作：{task[:50]}...")
        
        # 分析任务
        analysis = await self._analyze_task(task)
        
        # 识别需要的帮助
        needed_help = required_expertise or analysis.get("needed_expertise", [])
        
        if not needed_help:
            # 不需要协作，自己执行
            result = await self.execute(task)
            return {self.config.id: result.output}
        
        # 发起协作请求
        session_id = await self.collaboration_hub.request_collaboration(
            from_agent=self.config.id,
            to_expert_type=needed_help[0],
            task_description=task
        )
        
        # 等待响应
        responses = await self.collaboration_hub.wait_for_responses(session_id, timeout=30.0)
        
        if not responses:
            print("⚠️ 无 Agent 响应，自主执行")
            result = await self.execute(task)
            return {self.config.id: result.output}
        
        # 处理响应
        results = {}
        for response in responses:
            if response.collaboration_status == CollaborationStatus.ACCEPTED:
                # 委托任务
                await self.collaboration_hub.delegate_task(
                    session_id=session_id,
                    to_agent=response.from_agent,
                    task_description=task,
                    division=f"负责{response.from_agent}专业部分"
                )
                
                # 等待执行结果（简化处理）
                results[response.from_agent] = "任务已委托"
        
        return results
    
    async def _analyze_task(self, task: str) -> Dict:
        """分析任务，识别需要的专家类型"""
        # 使用 LLM 分析
        from .agent import DirectLLMRuntime
        
        runtime = DirectLLMRuntime(str(self.workspace_dir))
        
        prompt = f"""分析以下任务，识别需要的专家类型：

任务：{task}

输出 JSON 格式：
{{
    "needed_expertise": ["researcher", "writer"],
    "complexity": "medium",
    "estimated_time": 300
}}"""
        
        config = AgentConfig(
            id="analyzer",
            name="任务分析器",
            expert_type="planner",
            model="qwen3.5-plus"
        )
        
        result = await runtime.execute(prompt, AgentContext(task_id="analyze"), config)
        
        if result.success:
            import re
            json_match = re.search(r'\{.*\}', result.output, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        
        return {"needed_expertise": [], "complexity": "simple", "estimated_time": 60}


# ========== 使用示例 ==========

async def example_usage():
    """使用示例"""
    print("🧪 A2A 协作系统测试")
    print("=" * 50)
    
    # 创建协作中心
    hub = A2ACollaborationHub()
    
    # 测试协作请求
    session_id = await hub.request_collaboration(
        from_agent="agent_001",
        to_expert_type="researcher",
        task_description="研究 AI 行业发展趋势"
    )
    
    print(f"协作会话 ID: {session_id}")
    
    # 列出活跃会话
    sessions = hub.list_active_sessions()
    print(f"活跃会话：{len(sessions)}")
    
    print("\n✅ A2A 协作系统测试完成")


if __name__ == "__main__":
    asyncio.run(example_usage())

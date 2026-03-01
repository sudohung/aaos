"""
上下文管理模块

支持：
- 上下文压缩
- 快照恢复
- 跨任务共享
- 优先级管理
- 上下文搜索
- 过期策略
"""

import asyncio
import json
import re
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any, Set
from dataclasses import dataclass, field, asdict
import uuid

from .agent import AgentContext, DirectLLMRuntime, AgentConfig


# ========== 数据类 ==========

@dataclass
class ContextSnapshot:
    """上下文快照"""
    id: str
    task_id: str
    step_index: int
    context_summary: str
    key_facts: List[str]
    previous_results: List[str]
    shared_state: Dict[str, Any]
    critical_info: Dict[str, Any]
    important_info: Dict[str, Any]
    timestamp: float = field(default_factory=datetime.now().timestamp)
    ttl: int = 3600  # 生存时间 (秒)
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'ContextSnapshot':
        return cls(**data)
    
    def is_expired(self) -> bool:
        return (datetime.now().timestamp() - self.timestamp) > self.ttl


@dataclass
class PrioritizedContext:
    """优先级上下文"""
    task_id: str
    step_index: int = 0
    context_summary: str = ""
    key_facts: List[str] = field(default_factory=list)
    critical_info: Dict[str, Any] = field(default_factory=dict)  # 永不过期
    important_info: Dict[str, Any] = field(default_factory=dict)  # 长生命周期
    normal_info: Dict[str, Any] = field(default_factory=dict)  # 普通
    temporary_info: Dict[str, Any] = field(default_factory=dict)  # 临时
    previous_results: List[str] = field(default_factory=list)
    shared_state: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=datetime.now().timestamp)
    last_accessed: float = field(default_factory=datetime.now().timestamp)
    ttl: int = 7200  # 2 小时
    
    def add(self, key: str, value: Any, priority: str = "normal"):
        """添加信息到对应优先级"""
        if priority == "critical":
            self.critical_info[key] = value
        elif priority == "important":
            self.important_info[key] = value
        elif priority == "normal":
            self.normal_info[key] = value
        else:
            self.temporary_info[key] = value
        
        self.last_accessed = datetime.now().timestamp()
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取信息"""
        # 按优先级查找
        for info_dict in [self.critical_info, self.important_info, self.normal_info]:
            if key in info_dict:
                self.last_accessed = datetime.now().timestamp()
                return info_dict[key]
        
        self.last_accessed = datetime.now().timestamp()
        return default
    
    def get_all(self) -> Dict:
        """获取所有信息 (按优先级排序)"""
        self.last_accessed = datetime.now().timestamp()
        return {
            **self.critical_info,
            **self.important_info,
            **self.normal_info,
        }
    
    def is_expired(self) -> bool:
        """检查是否过期"""
        return (datetime.now().timestamp() - self.last_accessed) > self.ttl
    
    async def cleanup(self):
        """清理低优先级信息"""
        # 清理临时信息
        self.temporary_info.clear()
        
        # 如果普通信息过多，清理旧的
        if len(self.normal_info) > 100:
            items = list(self.normal_info.items())
            self.normal_info = dict(items[-50:])
        
        # 检查整体过期
        if self.is_expired():
            self.previous_results = []
            self.context_summary = "上下文已过期清理"
            self.normal_info.clear()
            print(f"🧹 上下文已清理 (TTL: {self.ttl}秒)")
        
        self.last_accessed = datetime.now().timestamp()


# ========== 上下文管理器 ==========

class ContextManager:
    """上下文管理器"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path("/home/hung/.openclaw/workspace")
        self.snapshots_dir = self.workspace_dir / "multi-agent-system" / "memory" / "context_snapshots"
        self.shared_dir = self.workspace_dir / "multi-agent-system" / "memory" / "shared_context"
        
        for d in [self.snapshots_dir, self.shared_dir]:
            d.mkdir(parents=True, exist_ok=True)
        
        # 全局上下文 (跨任务共享)
        self.global_context: Dict[str, Any] = {}
        
        # 用户级上下文
        self.user_contexts: Dict[str, Dict[str, Any]] = {}
        
        # 项目级上下文
        self.project_contexts: Dict[str, Dict[str, Any]] = {}
        
        # 加载现有快照
        self._load_snapshots()
        
        # 加载共享上下文
        self._load_shared_context()
    
    # ========== 快照管理 ==========
    
    async def create_snapshot(
        self,
        task_id: str,
        context: PrioritizedContext,
        ttl: int = 3600
    ) -> ContextSnapshot:
        """创建上下文快照"""
        snapshot = ContextSnapshot(
            id=f"snapshot_{uuid.uuid4().hex[:12]}",
            task_id=task_id,
            step_index=context.step_index,
            context_summary=context.context_summary,
            key_facts=context.key_facts.copy(),
            previous_results=context.previous_results[-10:].copy(),  # 只保存最近 10 步
            shared_state=context.shared_state.copy(),
            critical_info=context.critical_info.copy(),
            important_info=context.important_info.copy(),
            ttl=ttl
        )
        
        # 保存到文件
        await self._save_snapshot(snapshot)
        
        print(f"📸 快照已创建：{snapshot.id} (任务：{task_id}, 步骤：{context.step_index})")
        
        return snapshot
    
    async def _save_snapshot(self, snapshot: ContextSnapshot):
        """保存快照到文件"""
        snapshot_file = self.snapshots_dir / f"{snapshot.task_id}_{snapshot.id}.json"
        with open(snapshot_file, 'w', encoding='utf-8') as f:
            json.dump(snapshot.to_dict(), f, indent=2, ensure_ascii=False)
        
        # 更新索引
        await self._update_snapshot_index(snapshot.task_id, snapshot)
    
    async def _update_snapshot_index(self, task_id: str, snapshot: ContextSnapshot):
        """更新快照索引"""
        index_file = self.snapshots_dir / f"{task_id}_index.json"
        
        index = {}
        if index_file.exists():
            with open(index_file, 'r', encoding='utf-8') as f:
                index = json.load(f)
        
        index[snapshot.id] = {
            "step_index": snapshot.step_index,
            "timestamp": snapshot.timestamp,
            "ttl": snapshot.ttl
        }
        
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)
    
    def _load_snapshots(self):
        """加载现有快照索引"""
        # 简化实现，运行时动态加载
        pass
    
    async def restore_from_snapshot(self, task_id: str, snapshot_id: str = None) -> Optional[PrioritizedContext]:
        """从快照恢复上下文"""
        # 如果未指定 snapshot_id，找最新的
        if not snapshot_id:
            snapshot_id = await self._get_latest_snapshot_id(task_id)
        
        if not snapshot_id:
            return None
        
        # 加载快照文件
        snapshot_file = self.snapshots_dir / f"{task_id}_{snapshot_id}.json"
        if not snapshot_file.exists():
            return None
        
        with open(snapshot_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        snapshot = ContextSnapshot.from_dict(data)
        
        # 检查是否过期
        if snapshot.is_expired():
            print(f"⚠️ 快照已过期：{snapshot_id}")
            return None
        
        # 重建上下文
        context = PrioritizedContext(
            task_id=task_id,
            step_index=snapshot.step_index,
            context_summary=snapshot.context_summary,
            key_facts=snapshot.key_facts,
            previous_results=snapshot.previous_results,
            shared_state=snapshot.shared_state,
            critical_info=snapshot.critical_info,
            important_info=snapshot.important_info
        )
        
        print(f"✅ 上下文已恢复：{snapshot_id} (步骤：{context.step_index})")
        
        return context
    
    async def _get_latest_snapshot_id(self, task_id: str) -> Optional[str]:
        """获取最新快照 ID"""
        index_file = self.snapshots_dir / f"{task_id}_index.json"
        if not index_file.exists():
            return None
        
        with open(index_file, 'r', encoding='utf-8') as f:
            index = json.load(f)
        
        if not index:
            return None
        
        # 找时间最新的
        latest_id = max(index.keys(), key=lambda k: index[k]["timestamp"])
        return latest_id
    
    async def list_snapshots(self, task_id: str) -> List[Dict]:
        """列出任务的所有快照"""
        index_file = self.snapshots_dir / f"{task_id}_index.json"
        if not index_file.exists():
            return []
        
        with open(index_file, 'r', encoding='utf-8') as f:
            index = json.load(f)
        
        return [
            {"id": sid, **info}
            for sid, info in index.items()
        ]
    
    async def cleanup_snapshots(self, task_id: str = None):
        """清理过期快照"""
        if task_id:
            # 清理特定任务
            await self._cleanup_task_snapshots(task_id)
        else:
            # 清理所有任务
            for index_file in self.snapshots_dir.glob("*_index.json"):
                tid = index_file.stem.replace("_index", "")
                await self._cleanup_task_snapshots(tid)
    
    async def _cleanup_task_snapshots(self, task_id: str):
        """清理任务的过期快照"""
        index_file = self.snapshots_dir / f"{task_id}_index.json"
        if not index_file.exists():
            return
        
        with open(index_file, 'r', encoding='utf-8') as f:
            index = json.load(f)
        
        expired_ids = []
        for snapshot_id, info in index.items():
            snapshot_file = self.snapshots_dir / f"{task_id}_{snapshot_id}.json"
            if snapshot_file.exists():
                with open(snapshot_file, 'r', encoding='utf-8') as f:
                    snapshot_data = json.load(f)
                
                snapshot = ContextSnapshot.from_dict(snapshot_data)
                if snapshot.is_expired():
                    expired_ids.append(snapshot_id)
                    snapshot_file.unlink()  # 删除文件
        
        # 更新索引
        for expired_id in expired_ids:
            del index[expired_id]
        
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)
        
        if expired_ids:
            print(f"🧹 清理了 {len(expired_ids)} 个过期快照")
    
    # ========== 上下文压缩 ==========
    
    async def compress_context(
        self,
        context: PrioritizedContext,
        max_length: int = 5000
    ) -> PrioritizedContext:
        """压缩上下文"""
        current_length = len(json.dumps(context.previous_results, ensure_ascii=False))
        
        if current_length <= max_length:
            return context
        
        print(f"🗜️ 压缩上下文 (当前：{current_length} 字节，目标：{max_length} 字节)")
        
        # 使用 LLM 生成摘要
        runtime = DirectLLMRuntime(str(self.workspace_dir))
        config = AgentConfig(
            id="context_compressor",
            name="上下文压缩器",
            expert_type="writer",
            model="qwen3.5-plus",
            timeout=60
        )
        
        # 提取关键事实
        prompt = f"""请从以下任务执行历史中提取关键事实和数据：

{json.dumps(context.previous_results[-20:], indent=2, ensure_ascii=False)[:10000]}

要求:
1. 提取所有关键事实、数据、结论
2. 移除冗余和临时信息
3. 输出 JSON 列表格式：["事实 1", "事实 2", ...]

关键事实："""
        
        result = await runtime.execute(prompt, AgentContext(task_id=context.task_id), config)
        
        if result.success:
            # 解析关键事实
            import re
            json_match = re.search(r'\[.*\]', result.output, re.DOTALL)
            if json_match:
                try:
                    context.key_facts = json.loads(json_match.group())
                except:
                    pass
        
        # 生成上下文摘要
        summary_prompt = f"""请总结以下任务执行历史，保留关键信息：

{json.dumps(context.previous_results[-20:], indent=2, ensure_ascii=False)[:10000]}

要求:
1. 保留所有关键事实、数据、结论
2. 移除冗余和临时信息
3. 控制在 1000 字以内

摘要："""
        
        summary_result = await runtime.execute(summary_prompt, AgentContext(task_id=context.task_id), config)
        
        if summary_result.success:
            context.context_summary = summary_result.output
            context.previous_results = []  # 清空原始记录
            print(f"✅ 上下文压缩完成 (摘要长度：{len(context.context_summary)})")
        
        context.last_accessed = datetime.now().timestamp()
        
        return context
    
    # ========== 跨任务共享 ==========
    
    async def share_to_task(
        self,
        task_id: str,
        keys: List[str] = None,
        scope: str = "global"
    ) -> PrioritizedContext:
        """共享上下文到任务"""
        context = PrioritizedContext(task_id=task_id)
        
        if scope == "global":
            source = self.global_context
        elif scope == "user":
            source = self.user_contexts.get(task_id.split("_")[0], {})
        elif scope == "project":
            project_id = "_".join(task_id.split("_")[:2])
            source = self.project_contexts.get(project_id, {})
        else:
            source = {}
        
        if keys:
            # 共享指定 key
            for key in keys:
                if key in source:
                    context.shared_state[key] = source[key]
                    context.add(key, source[key], priority="important")
        else:
            # 共享全部
            context.shared_state.update(source)
            for key, value in source.items():
                context.add(key, value, priority="normal")
        
        print(f"📤 已共享 {len(context.shared_state)} 个上下文项到任务 {task_id}")
        
        return context
    
    async def update_global_context(self, task_id: str, key: str, value: Any, priority: str = "normal"):
        """更新全局上下文"""
        self.global_context[key] = value
        self.global_context[f"{key}_updated_by"] = task_id
        self.global_context[f"{key}_updated_at"] = datetime.now().timestamp()
        
        print(f"📢 全局上下文更新：{key} = {value} (任务：{task_id})")
        
        # 持久化
        await self._save_shared_context()
    
    async def update_user_context(self, user_id: str, key: str, value: Any):
        """更新用户级上下文"""
        if user_id not in self.user_contexts:
            self.user_contexts[user_id] = {}
        
        self.user_contexts[user_id][key] = value
        print(f"📢 用户上下文更新：{user_id}.{key} = {value}")
        
        await self._save_shared_context()
    
    async def update_project_context(self, project_id: str, key: str, value: Any):
        """更新项目级上下文"""
        if project_id not in self.project_contexts:
            self.project_contexts[project_id] = {}
        
        self.project_contexts[project_id][key] = value
        print(f"📢 项目上下文更新：{project_id}.{key} = {value}")
        
        await self._save_shared_context()
    
    async def _save_shared_context(self):
        """持久化共享上下文"""
        shared_file = self.shared_dir / "global.json"
        with open(shared_file, 'w', encoding='utf-8') as f:
            json.dump({
                "global": self.global_context,
                "users": self.user_contexts,
                "projects": self.project_contexts
            }, f, indent=2, ensure_ascii=False)
    
    def _load_shared_context(self):
        """加载共享上下文"""
        shared_file = self.shared_dir / "global.json"
        if shared_file.exists():
            with open(shared_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.global_context = data.get("global", {})
                self.user_contexts = data.get("users", {})
                self.project_contexts = data.get("projects", {})
            print(f"✅ 已加载共享上下文")
    
    # ========== 上下文搜索 ==========
    
    async def search_context(
        self,
        task_id: str,
        query: str,
        in_snapshot: bool = True
    ) -> List[Dict]:
        """搜索上下文"""
        results = []
        
        # 1. 搜索当前快照
        if in_snapshot:
            snapshots = await self.list_snapshots(task_id)
            for snapshot_info in snapshots:
                snapshot_file = self.snapshots_dir / f"{task_id}_{snapshot_info['id']}.json"
                if snapshot_file.exists():
                    with open(snapshot_file, 'r', encoding='utf-8') as f:
                        snapshot_data = json.load(f)
                    
                    # 搜索 key_facts
                    for fact in snapshot_data.get("key_facts", []):
                        if query.lower() in fact.lower():
                            results.append({
                                "type": "key_fact",
                                "content": fact,
                                "step": snapshot_info.get("step_index", 0),
                                "relevance": 1.0
                            })
                    
                    # 搜索 previous_results
                    for i, result in enumerate(snapshot_data.get("previous_results", [])):
                        if query.lower() in result.lower():
                            results.append({
                                "type": "previous_result",
                                "content": result[:200],
                                "step": snapshot_info.get("step_index", 0) + i,
                                "relevance": 0.8
                            })
        
        # 2. 搜索上下文摘要
        context = await self.restore_from_snapshot(task_id)
        if context:
            if query.lower() in context.context_summary.lower():
                results.append({
                    "type": "context_summary",
                    "content": context.context_summary[:500],
                    "step": context.step_index,
                    "relevance": 0.9
                })
            
            # 搜索关键事实
            for fact in context.key_facts:
                if query.lower() in fact.lower():
                    results.append({
                        "type": "key_fact",
                        "content": fact,
                        "step": context.step_index,
                        "relevance": 1.0
                    })
        
        # 按相关性排序
        results.sort(key=lambda x: x["relevance"], reverse=True)
        
        return results[:20]  # 返回前 20 个结果
    
    # ========== 工具方法 ==========
    
    def get_metrics(self) -> Dict:
        """获取上下文指标"""
        snapshot_count = len(list(self.snapshots_dir.glob("*_index.json")))
        
        return {
            "total_snapshots": snapshot_count,
            "global_context_size": len(self.global_context),
            "user_contexts_count": len(self.user_contexts),
            "project_contexts_count": len(self.project_contexts),
            "workspace_dir": str(self.workspace_dir)
        }


# ========== 使用示例 ==========

async def example_usage():
    """使用示例"""
    print("🧪 上下文管理测试")
    print("=" * 60)
    
    manager = ContextManager()
    
    # 1. 创建上下文
    print("\n1. 创建上下文")
    context = PrioritizedContext(task_id="task_001")
    context.add("user_name", "张三", priority="critical")
    context.add("task_goal", "分析财报", priority="critical")
    context.add("industry", "白酒行业", priority="important")
    context.previous_results = ["步骤 1 结果", "步骤 2 结果"]
    context.step_index = 2
    
    # 2. 创建快照
    print("\n2. 创建快照")
    snapshot = await manager.create_snapshot("task_001", context)
    print(f"快照 ID: {snapshot.id}")
    
    # 3. 跨任务共享
    print("\n3. 跨任务共享")
    await manager.update_global_context("task_001", "user_preference", "科技行业")
    
    new_context = await manager.share_to_task("task_002", ["user_preference"])
    print(f"共享的上下文：{new_context.shared_state}")
    
    # 4. 搜索上下文
    print("\n4. 搜索上下文")
    results = await manager.search_context("task_001", "财报")
    print(f"搜索结果：{len(results)} 条")
    
    # 5. 恢复快照
    print("\n5. 恢复快照")
    restored = await manager.restore_from_snapshot("task_001")
    if restored:
        print(f"恢复成功：步骤 {restored.step_index}")
    
    # 6. 获取指标
    print("\n6. 上下文指标")
    metrics = manager.get_metrics()
    print(f"快照数：{metrics['total_snapshots']}")
    
    print("\n✅ 测试完成")


if __name__ == "__main__":
    asyncio.run(example_usage())

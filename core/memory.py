"""
记忆系统模块

提供三层记忆架构：
- 短期记忆：当前任务的上下文 (内存)
- 中期记忆：任务级持久化 (文件)
- 长期记忆：跨任务学习 (向量/文件)

MVP 版本：实现基础任务记忆和共享状态
"""

import json
import yaml
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field, asdict
import hashlib


@dataclass
class MemoryEntry:
    """记忆条目"""
    id: str
    type: str  # "fact" | "decision" | "lesson" | "context"
    content: str
    task_id: Optional[str] = None
    created_at: float = field(default_factory=datetime.now().timestamp)
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskMemory:
    """任务记忆"""
    task_id: str
    description: str
    steps: List[Dict] = field(default_factory=list)
    results: List[str] = field(default_factory=list)
    decisions: List[str] = field(default_factory=list)
    lessons: List[str] = field(default_factory=list)
    created_at: float = field(default_factory=datetime.now().timestamp)
    updated_at: Optional[float] = None


class ShortTermMemory:
    """短期记忆 - 内存中的任务上下文"""
    
    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self.contexts: Dict[str, Dict[str, Any]] = {}
    
    def set(self, task_id: str, key: str, value: Any):
        """设置上下文值"""
        if task_id not in self.contexts:
            self.contexts[task_id] = {}
        
        self.contexts[task_id][key] = value
        
        # 清理旧上下文
        if len(self.contexts) > self.max_size:
            oldest = min(self.contexts.keys(), 
                        key=lambda k: self.contexts[k].get('_updated_at', 0))
            del self.contexts[oldest]
    
    def get(self, task_id: str, key: str, default: Any = None) -> Any:
        """获取上下文值"""
        return self.contexts.get(task_id, {}).get(key, default)
    
    def get_all(self, task_id: str) -> Dict[str, Any]:
        """获取任务的所有上下文"""
        return self.contexts.get(task_id, {})
    
    def clear(self, task_id: str):
        """清理任务上下文"""
        if task_id in self.contexts:
            del self.contexts[task_id]
    
    def clear_all(self):
        """清理所有上下文"""
        self.contexts.clear()


class MediumTermMemory:
    """中期记忆 - 任务级持久化"""
    
    def __init__(self, storage_dir: str = None):
        self.storage_dir = Path(storage_dir) if storage_dir else Path(
            "/home/hung/.openclaw/workspace/multi-agent-system/memory/tasks"
        )
        self.storage_dir.mkdir(parents=True, exist_ok=True)
    
    def save_task(self, task_memory: TaskMemory):
        """保存任务记忆"""
        task_dir = self.storage_dir / task_memory.task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        
        task_memory.updated_at = datetime.now().timestamp()
        
        memory_file = task_dir / "memory.json"
        with open(memory_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(task_memory), f, indent=2, ensure_ascii=False)
    
    def load_task(self, task_id: str) -> Optional[TaskMemory]:
        """加载任务记忆"""
        memory_file = self.storage_dir / task_id / "memory.json"
        
        if not memory_file.exists():
            return None
        
        with open(memory_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return TaskMemory(**data)
    
    def list_tasks(self) -> List[str]:
        """列出所有任务 ID"""
        return [d.name for d in self.storage_dir.iterdir() if d.is_dir()]
    
    def add_step(self, task_id: str, step: Dict):
        """添加步骤记录"""
        memory = self.load_task(task_id)
        if memory:
            memory.steps.append(step)
            self.save_task(memory)
    
    def add_result(self, task_id: str, result: str):
        """添加结果记录"""
        memory = self.load_task(task_id)
        if memory:
            memory.results.append(result)
            self.save_task(memory)
    
    def add_decision(self, task_id: str, decision: str):
        """添加决策记录"""
        memory = self.load_task(task_id)
        if memory:
            memory.decisions.append(decision)
            self.save_task(memory)
    
    def add_lesson(self, task_id: str, lesson: str):
        """添加经验教训"""
        memory = self.load_task(task_id)
        if memory:
            memory.lessons.append(lesson)
            self.save_task(memory)


class LongTermMemory:
    """长期记忆 - 跨任务学习"""
    
    def __init__(self, storage_dir: str = None):
        self.storage_dir = Path(storage_dir) if storage_dir else Path(
            "/home/hung/.openclaw/workspace/multi-agent-system/memory/shared"
        )
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.entries_file = self.storage_dir / "entries.jsonl"
        self.index_file = self.storage_dir / "index.json"
        
        self._load_index()
    
    def _load_index(self):
        """加载索引"""
        if self.index_file.exists():
            with open(self.index_file, 'r', encoding='utf-8') as f:
                self.index = json.load(f)
        else:
            self.index = {"entries": [], "tags": {}}
    
    def _save_index(self):
        """保存索引"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.index, f, indent=2, ensure_ascii=False)
    
    def add(self, entry: MemoryEntry):
        """添加记忆条目"""
        # 添加到 JSONL 文件
        with open(self.entries_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(asdict(entry), ensure_ascii=False) + '\n')
        
        # 更新索引
        self.index["entries"].append({
            "id": entry.id,
            "type": entry.type,
            "created_at": entry.created_at,
            "tags": entry.tags
        })
        
        # 更新标签索引
        for tag in entry.tags:
            if tag not in self.index["tags"]:
                self.index["tags"][tag] = []
            self.index["tags"][tag].append(entry.id)
        
        self._save_index()
    
    def search(self, query: str = None, tags: List[str] = None, 
               entry_type: str = None) -> List[MemoryEntry]:
        """搜索记忆"""
        results = []
        
        if not self.entries_file.exists():
            return results
        
        with open(self.entries_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line.strip())
                    entry = MemoryEntry(**data)
                    
                    # 过滤
                    if entry_type and entry.type != entry_type:
                        continue
                    
                    if tags and not any(t in entry.tags for t in tags):
                        continue
                    
                    if query and query.lower() not in entry.content.lower():
                        continue
                    
                    results.append(entry)
                except:
                    continue
        
        return results
    
    def get_lessons(self, topic: str = None) -> List[str]:
        """获取经验教训"""
        entries = self.search(entry_type="lesson", query=topic)
        return [e.content for e in entries]
    
    def get_decisions(self, topic: str = None) -> List[str]:
        """获取历史决策"""
        entries = self.search(entry_type="decision", query=topic)
        return [e.content for e in entries]


class MemoryManager:
    """记忆管理器 - 统一管理三层记忆"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path(
            "/home/hung/.openclaw/workspace"
        )
        
        self.short_term = ShortTermMemory()
        self.medium_term = MediumTermMemory(
            str(self.workspace_dir / "multi-agent-system" / "memory" / "tasks")
        )
        self.long_term = LongTermMemory(
            str(self.workspace_dir / "multi-agent-system" / "memory" / "shared")
        )
    
    def init_task(self, task_id: str, description: str):
        """初始化任务记忆"""
        task_memory = TaskMemory(
            task_id=task_id,
            description=description
        )
        self.medium_term.save_task(task_memory)
        self.short_term.set(task_id, "_description", description)
        self.short_term.set(task_id, "_created_at", datetime.now().timestamp())
    
    def add_step_result(self, task_id: str, step_index: int, 
                       expert_type: str, result: str):
        """添加步骤结果"""
        # 中期记忆
        self.medium_term.add_step(task_id, {
            "step_index": step_index,
            "expert_type": expert_type,
            "result": result[:1000],  # 截断保存
            "timestamp": datetime.now().timestamp()
        })
        self.medium_term.add_result(task_id, result)
        
        # 短期记忆
        self.short_term.set(task_id, f"step_{step_index}_result", result)
    
    def save_decision(self, task_id: str, decision: str, tags: List[str] = None):
        """保存决策"""
        # 中期记忆
        self.medium_term.add_decision(task_id, decision)
        
        # 长期记忆
        entry = MemoryEntry(
            id=f"dec_{task_id}_{len(decision)}",
            type="decision",
            content=decision,
            task_id=task_id,
            tags=tags or []
        )
        self.long_term.add(entry)
    
    def save_lesson(self, task_id: str, lesson: str, tags: List[str] = None):
        """保存经验教训"""
        # 中期记忆
        self.medium_term.add_lesson(task_id, lesson)
        
        # 长期记忆
        entry = MemoryEntry(
            id=f"les_{task_id}_{len(lesson)}",
            type="lesson",
            content=lesson,
            task_id=task_id,
            tags=tags or []
        )
        self.long_term.add(entry)
    
    def get_task_context(self, task_id: str) -> Dict[str, Any]:
        """获取任务完整上下文"""
        # 从短期记忆获取
        short_context = self.short_term.get_all(task_id)
        
        # 从中期记忆获取
        task_memory = self.medium_term.load_task(task_id)
        medium_context = {}
        if task_memory:
            medium_context = {
                "description": task_memory.description,
                "steps_count": len(task_memory.steps),
                "results_count": len(task_memory.results),
                "decisions": task_memory.decisions,
                "lessons": task_memory.lessons
            }
        
        return {
            "short_term": short_context,
            "medium_term": medium_context
        }
    
    def search_related_lessons(self, query: str) -> List[str]:
        """搜索相关经验"""
        return self.long_term.get_lessons(query)
    
    def cleanup_task(self, task_id: str):
        """清理任务短期记忆"""
        self.short_term.clear(task_id)


# ========== 使用示例 ==========

async def example_usage():
    """使用示例"""
    manager = MemoryManager()
    
    # 初始化任务
    manager.init_task("task_001", "研究 AI 行业趋势")
    
    # 添加步骤结果
    manager.add_step_result(
        "task_001", 
        step_index=1,
        expert_type="researcher",
        result="AI 行业 2026 年增长 35%..."
    )
    
    # 保存决策
    manager.save_decision(
        "task_001",
        "选择专注于生成式 AI 领域",
        tags=["strategy", "focus"]
    )
    
    # 保存经验
    manager.save_lesson(
        "task_001",
        "研究类任务应该先收集数据再分析",
        tags=["workflow", "research"]
    )
    
    # 获取上下文
    context = manager.get_task_context("task_001")
    print(f"任务上下文：{json.dumps(context, indent=2, ensure_ascii=False)}")
    
    # 搜索相关经验
    lessons = manager.search_related_lessons("研究")
    print(f"相关经验：{lessons}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())

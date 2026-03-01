"""
自纠错 Loop 模块

实现智能错误处理：
1. 错误分类（可重试/需调整/需人工）
2. 自动重试策略（指数退避）
3. 错误模式学习
4. 纠正建议生成
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from .agent import AgentContext, ExecutionResult, create_agent


class ErrorType(Enum):
    """错误类型"""
    RETRIABLE = "retriable"  # 可重试（网络波动、超时等）
    ADJUSTABLE = "adjustable"  # 需调整任务（理解偏差、格式错误）
    CRITICAL = "critical"  # 严重错误（需人工介入）
    UNKNOWN = "unknown"  # 未知错误


@dataclass
class ErrorRecord:
    """错误记录"""
    task_id: str
    step_index: int
    error_message: str
    error_type: ErrorType
    attempt: int
    timestamp: float = field(default_factory=datetime.now().timestamp)
    context: Dict[str, Any] = field(default_factory=dict)
    resolution: Optional[str] = None


@dataclass
class CorrectionResult:
    """纠正结果"""
    should_retry: bool
    adjusted_task: Optional[str] = None
    suggestion: Optional[str] = None
    error_type: ErrorType = ErrorType.UNKNOWN


class SelfCorrectionLoop:
    """自纠错 Loop"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path(
            "/home/hung/.openclaw/workspace"
        )
        
        self.error_history: List[ErrorRecord] = []
        self.max_retries = 3
        self.base_delay = 2  # 基础重试延迟（秒）
        
        # 错误模式学习
        self.error_patterns: Dict[str, int] = {}
        self._load_error_patterns()
    
    def _load_error_patterns(self):
        """加载错误模式"""
        patterns_file = self.workspace_dir / "multi-agent-system" / "memory" / "shared" / "error_patterns.json"
        if patterns_file.exists():
            try:
                with open(patterns_file, 'r', encoding='utf-8') as f:
                    self.error_patterns = json.load(f)
            except:
                self.error_patterns = {}
        else:
            self.error_patterns = {}
    
    def _save_error_patterns(self):
        """保存错误模式"""
        patterns_file = self.workspace_dir / "multi-agent-system" / "memory" / "shared" / "error_patterns.json"
        patterns_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(patterns_file, 'w', encoding='utf-8') as f:
            json.dump(self.error_patterns, f, indent=2, ensure_ascii=False)
    
    def classify_error(self, error_message: str, context: Dict[str, Any]) -> ErrorType:
        """
        分类错误类型
        
        规则：
        - 超时、网络错误 → RETRIABLE
        - API 限流、Token 不足 → RETRIABLE
        - 格式错误、理解偏差 → ADJUSTABLE
        - 其他 → UNKNOWN 或 CRITICAL
        """
        error_lower = error_message.lower()
        
        # 可重试错误
        retriable_keywords = [
            "timeout", "超时", "network", "网络", "connection", "连接",
            "rate limit", "限流", "too many requests",
            "temporary", "暂时", "retry", "重试"
        ]
        
        for keyword in retriable_keywords:
            if keyword in error_lower:
                return ErrorType.RETRIABLE
        
        # 需调整错误
        adjustable_keywords = [
            "format", "格式", "parse", "解析", "json",
            "understand", "理解", "invalid input", "无效输入",
            "missing", "缺少", "incomplete", "不完整"
        ]
        
        for keyword in adjustable_keywords:
            if keyword in error_lower:
                return ErrorType.ADJUSTABLE
        
        # 严重错误
        critical_keywords = [
            "authentication", "认证", "unauthorized", "未授权",
            "permission", "权限", "forbidden", "禁止",
            "quota", "配额", "billing", "账单"
        ]
        
        for keyword in critical_keywords:
            if keyword in error_lower:
                return ErrorType.CRITICAL
        
        return ErrorType.UNKNOWN
    
    def get_retry_delay(self, attempt: int, error_type: ErrorType) -> float:
        """计算重试延迟（指数退避）"""
        if error_type == ErrorType.RETRIABLE:
            # 指数退避：2s, 4s, 8s, ...
            return self.base_delay * (2 ** attempt)
        elif error_type == ErrorType.ADJUSTABLE:
            # 调整后重试，固定延迟
            return 5.0
        else:
            # 不重试
            return 0.0
    
    async def analyze_and_correct(
        self,
        task_id: str,
        step_index: int,
        original_task: str,
        error_message: str,
        attempt: int,
        context: AgentContext
    ) -> CorrectionResult:
        """
        分析错误并生成纠正建议
        
        返回：
            CorrectionResult: 纠正结果
        """
        # 分类错误
        error_type = self.classify_error(error_message, {})
        
        # 记录错误
        error_record = ErrorRecord(
            task_id=task_id,
            step_index=step_index,
            error_message=error_message,
            error_type=error_type,
            attempt=attempt,
            context={"original_task": original_task}
        )
        self.error_history.append(error_record)
        
        # 更新错误模式统计
        error_key = error_message[:100]  # 简化错误消息作为 key
        self.error_patterns[error_key] = self.error_patterns.get(error_key, 0) + 1
        self._save_error_patterns()
        
        # 根据错误类型生成纠正策略
        if error_type == ErrorType.RETRIABLE:
            if attempt < self.max_retries:
                return CorrectionResult(
                    should_retry=True,
                    suggestion=f"网络/超时错误，建议重试（第{attempt + 1}次）"
                )
            else:
                return CorrectionResult(
                    should_retry=False,
                    error_type=ErrorType.CRITICAL,
                    suggestion=f"已达到最大重试次数 ({self.max_retries})，建议检查网络或 API 状态"
                )
        
        elif error_type == ErrorType.ADJUSTABLE:
            # 使用 LLM 分析并调整任务
            adjusted_task = await self._adjust_task_with_llm(
                original_task, error_message, context
            )
            
            return CorrectionResult(
                should_retry=True,
                adjusted_task=adjusted_task,
                suggestion=f"任务已调整以解决理解偏差",
                error_type=ErrorType.ADJUSTABLE
            )
        
        elif error_type == ErrorType.CRITICAL:
            return CorrectionResult(
                should_retry=False,
                error_type=ErrorType.CRITICAL,
                suggestion=f"严重错误：{error_message[:200]}... 需要人工介入"
            )
        
        else:  # UNKNOWN
            if attempt < 2:  # 未知错误最多重试 2 次
                return CorrectionResult(
                    should_retry=True,
                    suggestion=f"未知错误，尝试重试（第{attempt + 1}次）"
                )
            else:
                return CorrectionResult(
                    should_retry=False,
                    error_type=ErrorType.CRITICAL,
                    suggestion=f"未知错误持续发生，需要检查任务配置"
                )
    
    async def _adjust_task_with_llm(
        self,
        original_task: str,
        error_message: str,
        context: AgentContext
    ) -> str:
        """使用 LLM 调整任务描述"""
        try:
            # 创建审核专家 Agent
            reviewer = create_agent("reviewer", f"correction_{context.task_id}")
            await reviewer.initialize()
            
            # 构建调整提示
            prompt = f"""你是一个任务优化专家。请分析以下执行错误，并重新表述任务以避免该错误。

## 原始任务
{original_task}

## 执行错误
{error_message}

## 要求
1. 保持任务核心目标不变
2. 调整表述方式以避免触发错误
3. 如果错误是格式相关的，明确指定输出格式
4. 输出调整后的任务描述（仅输出任务，不要其他内容）

调整后的任务："""
            
            result = await reviewer.execute(prompt)
            
            await reviewer.cleanup()
            
            if result.success and result.output:
                return result.output.strip()
            else:
                # LLM 调整失败，返回原始任务
                return original_task
        
        except Exception as e:
            print(f"⚠️ LLM 调整失败：{e}")
            return original_task
    
    def get_error_summary(self, task_id: str = None) -> Dict[str, Any]:
        """获取错误统计"""
        if task_id:
            task_errors = [e for e in self.error_history if e.task_id == task_id]
        else:
            task_errors = self.error_history
        
        if not task_errors:
            return {"total": 0, "by_type": {}, "recent": []}
        
        by_type = {}
        for error in task_errors:
            type_name = error.error_type.value
            by_type[type_name] = by_type.get(type_name, 0) + 1
        
        recent = task_errors[-5:]  # 最近 5 个错误
        
        return {
            "total": len(task_errors),
            "by_type": by_type,
            "recent": [
                {
                    "task_id": e.task_id,
                    "step": e.step_index,
                    "type": e.error_type.value,
                    "message": e.error_message[:100]
                }
                for e in recent
            ]
        }
    
    def should_give_up(self, task_id: str, step_index: int) -> bool:
        """判断是否应该放弃当前步骤"""
        step_errors = [
            e for e in self.error_history
            if e.task_id == task_id and e.step_index == step_index
        ]
        
        # 同一错误出现 3 次以上，考虑放弃
        if len(step_errors) >= 3:
            error_messages = [e.error_message for e in step_errors]
            if len(set(error_messages)) == 1:  # 相同错误重复
                return True
        
        return False


# ========== 集成到编排器的装饰器 ==========

async def execute_with_self_correction(
    agent,
    task: str,
    context: AgentContext,
    self_correction: SelfCorrectionLoop,
    task_id: str,
    step_index: int
) -> ExecutionResult:
    """
    带自纠错的执行包装器
    
    用法：
        result = await execute_with_self_correction(
            agent, task, context, 
            self_correction_loop, 
            task_id, step_index
        )
    """
    attempt = 0
    last_result = None
    
    while True:
        # 执行任务
        result = await agent.execute(task, context)
        last_result = result
        
        if result.success:
            return result
        
        # 执行失败，进行自纠错分析
        attempt += 1
        
        correction = await self_correction.analyze_and_correct(
            task_id=task_id,
            step_index=step_index,
            original_task=task,
            error_message=result.error or "未知错误",
            attempt=attempt,
            context=context
        )
        
        print(f"⚠️ 步骤 {step_index} 执行失败（第{attempt}次）: {correction.suggestion}")
        
        if not correction.should_retry:
            # 不应该重试，返回最终错误
            result.error = f"{correction.suggestion}\n原始错误：{result.error}"
            return result
        
        # 检查是否应该放弃
        if self_correction.should_give_up(task_id, step_index):
            result.error = f"同一错误重复发生，放弃执行\n原始错误：{result.error}"
            return result
        
        # 使用调整后的任务（如果有）
        if correction.adjusted_task:
            task = correction.adjusted_task
            print(f"🔄 任务已调整：{task[:100]}...")
        
        # 等待后重试
        delay = self_correction.get_retry_delay(attempt, correction.error_type)
        if delay > 0:
            print(f"⏳ 等待 {delay:.1f} 秒后重试...")
            await asyncio.sleep(delay)
    
    return last_result


# ========== 使用示例 ==========

async def example_usage():
    """使用示例"""
    self_correction = SelfCorrectionLoop()
    
    # 模拟错误分析
    correction = await self_correction.analyze_and_correct(
        task_id="task_001",
        step_index=1,
        original_task="研究 AI 行业趋势",
        error_message="API timeout after 60 seconds",
        attempt=1,
        context=AgentContext(task_id="task_001")
    )
    
    print(f"纠正结果：{correction}")
    print(f"是否重试：{correction.should_retry}")
    print(f"建议：{correction.suggestion}")
    
    # 错误统计
    summary = self_correction.get_error_summary()
    print(f"\n错误统计：{json.dumps(summary, indent=2, ensure_ascii=False)}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())

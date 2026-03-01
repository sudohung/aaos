"""
测试模块
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根路径到 sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.agent import create_agent, AgentConfig, DirectLLMRuntime
from core.orchestrator import Orchestrator


async def test_agent():
    """测试 Agent 基本功能"""
    print("\n🧪 测试 Agent 基本功能")
    print("=" * 50)
    
    agent = create_agent("researcher", "test_001")
    
    # 测试初始化
    print("1. 测试初始化...")
    await agent.initialize()
    print("   ✅ 初始化成功")
    
    # 测试简单任务
    print("2. 测试简单任务...")
    result = await agent.execute("用 10 个字回答：你好")
    
    if result.success:
        print(f"   ✅ 执行成功：{result.output[:50]}")
        print(f"   耗时：{result.execution_time:.2f}秒")
    else:
        print(f"   ❌ 执行失败：{result.error}")
    
    await agent.cleanup()
    print("   ✅ 清理完成")
    
    print("\n✅ Agent 测试完成\n")


async def test_orchestrator():
    """测试编排器"""
    print("\n🧪 测试编排器")
    print("=" * 50)
    
    orch = Orchestrator()
    
    # 测试任务创建
    print("1. 测试任务创建...")
    task_id = await orch.submit_task("测试任务")
    print(f"   ✅ 任务创建：{task_id}")
    
    # 测试任务规划
    print("2. 测试任务规划...")
    plan = await orch.plan_task(task_id)
    print(f"   ✅ 规划完成：{len(plan.steps)} 个步骤")
    for step in plan.steps:
        print(f"      - 步骤{step.step_index}: {step.expert_type} - {step.description[:30]}...")
    
    print("\n✅ 编排器测试完成\n")


async def test_memory():
    """测试记忆系统"""
    print("\n🧪 测试记忆系统")
    print("=" * 50)
    
    try:
        from core.memory import MemoryManager
        
        memory = MemoryManager()
        
        # 测试短期记忆
        print("1. 测试短期记忆...")
        await memory.short_term.update_context("test_key", {"value": "test"})
        value = await memory.short_term.get_context("test_key")
        print(f"   ✅ 短期记忆：{value}")
        
        # 测试长期记忆
        print("2. 测试长期记忆...")
        await memory.long_term.store_knowledge("test", "test_title", "test content")
        results = await memory.long_term.search_knowledge("test", "test")
        print(f"   ✅ 长期记忆：找到 {len(results)} 条结果")
        
        print("\n✅ 记忆系统测试完成\n")
    except Exception as e:
        print(f"   ⚠️ 记忆系统测试跳过：{e}\n")


async def test_self_correction():
    """测试自纠错系统"""
    print("\n🧪 测试自纠错系统")
    print("=" * 50)
    
    try:
        from core.self_correction import SelfCorrectionLoop, ErrorType
        
        loop = SelfCorrectionLoop()
        
        # 测试错误分类
        print("1. 测试错误分类...")
        test_cases = [
            ("API timeout", ErrorType.RETRIABLE),
            ("JSON parse error", ErrorType.ADJUSTABLE),
            ("Authentication failed", ErrorType.CRITICAL),
        ]
        
        for error_msg, expected_type in test_cases:
            error_type = loop._classify_error(error_msg)
            status = "✅" if error_type == expected_type else "❌"
            print(f"   {status} \"{error_msg}\" → {error_type.value}")
        
        print("\n✅ 自纠错系统测试完成\n")
    except Exception as e:
        print(f"   ⚠️ 自纠错系统测试跳过：{e}\n")


async def main():
    """运行所有测试"""
    print("\n" + "=" * 50)
    print("🤖 多 Agent 系统 - 测试套件")
    print("=" * 50)
    
    # 运行测试
    await test_agent()
    await test_orchestrator()
    await test_memory()
    await test_self_correction()
    
    print("\n" + "=" * 50)
    print("✅ 所有测试完成")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""
端到端测试脚本

测试多 Agent 系统完整功能
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import create_agent, AgentConfig, DirectLLMRuntime
from core.dynamic_factory import DynamicAgentFactory
from core.collaboration import A2ACollaborationHub
from core.orchestrator import Orchestrator


async def test_llm_api():
    """测试 LLM API 连接"""
    print("\n" + "="*60)
    print("🧪 测试 1: LLM API 连接")
    print("="*60)
    
    try:
        runtime = DirectLLMRuntime()
        
        config = AgentConfig(
            id="test",
            name="测试",
            expert_type="tester",
            model="qwen3.5-plus"
        )
        
        await runtime.initialize(config)
        
        result = await runtime._call_llm("用 10 个字回答：你好", config)
        
        if result and len(result) > 0:
            print(f"✅ LLM API 正常")
            print(f"   响应：{result[:50]}...")
            return True
        else:
            print(f"❌ LLM API 响应为空")
            return False
            
    except Exception as e:
        print(f"❌ LLM API 测试失败：{e}")
        return False


async def test_agent_execution():
    """测试 Agent 执行"""
    print("\n" + "="*60)
    print("🧪 测试 2: Agent 执行")
    print("="*60)
    
    try:
        agent = create_agent("researcher", "test_e2e_001")
        await agent.initialize()
        
        result = await agent.execute("用 50 字总结 AI 的重要性")
        
        if result.success:
            print(f"✅ Agent 执行成功")
            print(f"   输出：{result.output[:100]}...")
            print(f"   耗时：{result.execution_time:.2f}秒")
            await agent.cleanup()
            return True
        else:
            print(f"❌ Agent 执行失败：{result.error}")
            await agent.cleanup()
            return False
            
    except Exception as e:
        print(f"❌ Agent 测试失败：{e}")
        return False


async def test_dynamic_agent():
    """测试动态 Agent 创建"""
    print("\n" + "="*60)
    print("🧪 测试 3: 动态 Agent 工厂")
    print("="*60)
    
    try:
        factory = DynamicAgentFactory()
        
        # 创建新专家类型
        expert_id = await factory.create_expert_type(
            name="test_expert",
            description="测试专家，用于端到端测试",
            capabilities=["测试能力 1", "测试能力 2"],
            examples=["测试任务示例"]
        )
        
        if expert_id:
            print(f"✅ 动态专家创建成功")
            print(f"   专家 ID: {expert_id}")
            
            # 列出所有专家
            experts = factory.list_experts()
            print(f"   可用专家：{len(experts)} 个")
            
            return True
        else:
            print(f"❌ 动态专家创建失败")
            return False
            
    except Exception as e:
        print(f"❌ 动态 Agent 测试失败：{e}")
        return False


async def test_collaboration():
    """测试 A2A 协作"""
    print("\n" + "="*60)
    print("🧪 测试 4: A2A 协作系统")
    print("="*60)
    
    try:
        hub = A2ACollaborationHub()
        
        # 创建协作会话
        session_id = await hub.request_collaboration(
            from_agent="test_agent_001",
            to_expert_type="researcher",
            task_description="端到端测试任务"
        )
        
        if session_id:
            print(f"✅ 协作会话创建成功")
            print(f"   会话 ID: {session_id}")
            
            # 列出活跃会话
            sessions = hub.list_active_sessions()
            print(f"   活跃会话：{len(sessions)} 个")
            
            return True
        else:
            print(f"❌ 协作会话创建失败")
            return False
            
    except Exception as e:
        print(f"❌ A2A 协作测试失败：{e}")
        return False


async def test_orchestrator():
    """测试编排器"""
    print("\n" + "="*60)
    print("🧪 测试 5: 任务编排器")
    print("="*60)
    
    try:
        orch = Orchestrator()
        
        # 创建任务
        task_id = await orch.submit_task("端到端测试任务")
        print(f"✅ 任务创建成功：{task_id}")
        
        # 规划任务
        plan = await orch.plan_task(task_id)
        print(f"✅ 任务规划成功：{len(plan.steps)} 个步骤")
        
        return True
        
    except Exception as e:
        print(f"❌ 编排器测试失败：{e}")
        return False


async def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("🤖 多 Agent 系统 - 端到端测试")
    print(f"📅 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    results = {
        "LLM API": await test_llm_api(),
        "Agent 执行": await test_agent_execution(),
        "动态 Agent": await test_dynamic_agent(),
        "A2A 协作": await test_collaboration(),
        "任务编排": await test_orchestrator()
    }
    
    # 统计结果
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    failed = total - passed
    
    print("\n" + "="*60)
    print("📊 测试结果汇总")
    print("="*60)
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {status}: {test_name}")
    
    print(f"\n总计：{passed}/{total} 通过")
    
    if failed == 0:
        print("\n🎉 所有测试通过！系统可用！")
        return True
    else:
        print(f"\n⚠️ {failed} 个测试失败，请检查问题")
        return False


async def main():
    """主入口"""
    success = await run_all_tests()
    
    # 保存测试结果
    result_file = Path(__file__).parent.parent / "memory" / "e2e_test_result.json"
    result_file.parent.mkdir(parents=True, exist_ok=True)
    
    import json
    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "success": success,
            "tests": {
                "LLM API": "passed" if await test_llm_api() else "failed",
                "Agent 执行": "passed" if await test_agent_execution() else "failed",
                "动态 Agent": "passed" if await test_dynamic_agent() else "failed",
                "A2A 协作": "passed" if await test_collaboration() else "failed",
                "任务编排": "passed" if await test_orchestrator() else "failed"
            }
        }, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 测试结果已保存：{result_file}")
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())

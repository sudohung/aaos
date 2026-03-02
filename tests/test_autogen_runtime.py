#!/usr/bin/env python3
"""
测试 AutoGen 运行时切换和工具调用
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

async def test_autogen_switch():
    """测试 AutoGen 运行时切换"""
    print("\n" + "="*60)
    print("🧪 测试 1: AutoGen 运行时切换")
    print("="*60)
    
    try:
        from core.runtime_abstraction import create_runtime_manager
        
        manager = create_runtime_manager()
        
        # 列出可用运行时
        print("\n1. 列出可用运行时")
        runtimes = manager.list_available_runtimes()
        for name, info in runtimes.items():
            print(f"   {name}: {info.description}")
            print(f"      工具调用：{info.capabilities.get('tool_calling', False)}")
        
        # 切换到 AutoGen
        print("\n2. 切换到 AutoGen 运行时")
        runtime = await manager.switch_runtime("autogen")
        print(f"   当前运行时：{runtime.get_info().name}")
        print(f"   支持工具调用：{runtime.supports_tool_calling()}")
        
        print("\n✅ AutoGen 运行时切换成功")
        return True
        
    except Exception as e:
        print(f"\n❌ 切换失败：{e}")
        import traceback
        traceback.print_exc()
        return False


async def test_tool_calling():
    """测试工具调用"""
    print("\n" + "="*60)
    print("🧪 测试 2: 工具调用")
    print("="*60)
    
    try:
        from core.autogen_integration import tool_registry
        
        # 列出工具
        print("\n1. 可用工具:")
        tools = tool_registry.get_tools()
        for tool in tools:
            print(f"   - {tool['function']['name']}: {tool['function']['description']}")
        
        # 测试 read_file
        print("\n2. 测试 read_file 工具")
        result = tool_registry.execute("read_file", {"path": "/etc/hosts"})
        if len(result) > 0:
            print(f"   ✅ read_file: 成功 (读取 {len(result)} 字节)")
        else:
            print(f"   ❌ read_file: 失败")
        
        # 测试 list_files
        print("\n3. 测试 list_files 工具")
        result = tool_registry.execute("list_files", {
            "dir_path": "/home/hung/.openclaw/workspace/multi-agent-system/core"
        })
        if len(result) > 0:
            print(f"   ✅ list_files: 成功 (列出 {result.count(chr(10))+1} 个文件)")
        else:
            print(f"   ❌ list_files: 失败")
        
        # 测试 write_file
        print("\n4. 测试 write_file 工具")
        test_file = "/tmp/test_autogen.txt"
        result = tool_registry.execute("write_file", {
            "path": test_file,
            "content": "AutoGen 工具调用测试"
        })
        print(f"   {'✅' if '成功' in result else '❌'} write_file: {result}")
        
        print("\n✅ 工具调用测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 工具调用失败：{e}")
        import traceback
        traceback.print_exc()
        return False


async def test_autogen_execution():
    """测试 AutoGen 任务执行"""
    print("\n" + "="*60)
    print("🧪 测试 3: AutoGen 任务执行")
    print("="*60)
    
    try:
        from core.autogen_integration import AutoGenTaskExecutor
        
        executor = AutoGenTaskExecutor()
        
        print("\n1. 执行简单任务")
        result = await executor.execute(
            task="用 10 个字回答你好",
            expert_type="researcher",
            max_turns=3
        )
        print(f"   结果：{result[:100]}")
        
        print("\n✅ AutoGen 任务执行测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 执行失败：{e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主测试"""
    print("\n" + "="*60)
    print("🤖 AutoGen 运行时测试")
    print("="*60)
    
    results = {
        "运行时切换": await test_autogen_switch(),
        "工具调用": await test_tool_calling(),
        "任务执行": await test_autogen_execution()
    }
    
    # 统计
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    print("\n" + "="*60)
    print("📊 测试结果")
    print("="*60)
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {status}: {test_name}")
    
    print(f"\n总计：{passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠️ {total-passed} 个测试失败")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)

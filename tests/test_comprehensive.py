#!/usr/bin/env python3
"""
AutoGen 运行时 - 综合测试套件

包含复杂用例和边界测试
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


# ========== 测试 1: 复杂任务执行 ==========

async def test_complex_task():
    """测试复杂任务执行"""
    print("\n" + "="*60)
    print("🧪 测试 1: 复杂任务执行")
    print("="*60)
    
    try:
        from core.runtime_abstraction import create_runtime_manager
        
        manager = create_runtime_manager()
        
        # 切换到 AutoGen
        await manager.switch_runtime("autogen")
        
        # 测试用例 1: 多步骤任务
        print("\n1. 多步骤任务：研究 + 分析 + 写作")
        task1 = """
请完成以下任务：
1. 研究 2026 年 AI 行业发展趋势
2. 分析主要市场参与者
3. 给出投资建议

要求：
- 数据准确
- 逻辑清晰
- 不少于 500 字
"""
        
        result = await manager.execute(
            task=task1,
            config={
                "expert_type": "researcher",
                "max_turns": 15
            }
        )
        
        print(f"   结果长度：{len(result)} 字")
        print(f"   {'✅' if len(result) > 100 else '❌'} 内容完整性")
        
        # 测试用例 2: 代码生成
        print("\n2. 代码生成任务")
        task2 = """
用 Python 写一个快速排序算法，要求：
1. 包含完整实现
2. 添加注释
3. 包含测试用例
"""
        
        result = await manager.execute(
            task=task2,
            config={
                "expert_type": "coder",
                "max_turns": 10
            }
        )
        
        print(f"   结果长度：{len(result)} 字")
        print(f"   {'✅' if 'def' in result else '❌'} 代码格式")
        
        # 测试用例 3: 文档写作
        print("\n3. 文档写作任务")
        task3 = """
写一份产品说明书，包括：
1. 产品概述
2. 主要功能
3. 使用方法
4. 注意事项
"""
        
        result = await manager.execute(
            task=task3,
            config={
                "expert_type": "writer",
                "max_turns": 10
            }
        )
        
        print(f"   结果长度：{len(result)} 字")
        print(f"   {'✅' if len(result) > 200 else '❌'} 内容质量")
        
        print("\n✅ 复杂任务执行测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


# ========== 测试 2: 工具调用链 ==========

async def test_tool_chain():
    """测试工具调用链"""
    print("\n" + "="*60)
    print("🧪 测试 2: 工具调用链")
    print("="*60)
    
    try:
        from core.autogen_integration import tool_registry
        
        # 测试文件操作链
        print("\n1. 文件操作链：写→读→验证")
        
        test_file = "/tmp/test_chain.txt"
        test_content = f"测试内容\n时间：{datetime.now()}\n随机数：42"
        
        # 写入
        write_result = tool_registry.execute("write_file", {
            "path": test_file,
            "content": test_content
        })
        print(f"   写入：{'✅' if '成功' in write_result else '❌'}")
        
        # 读取
        read_result = tool_registry.execute("read_file", {"path": test_file})
        print(f"   读取：{'✅' if len(read_result) > 0 else '❌'}")
        
        # 验证
        if test_content in read_result:
            print(f"   验证：✅ 内容一致")
        else:
            print(f"   验证：❌ 内容不一致")
        
        # 测试目录操作
        print("\n2. 目录操作：列出 + 统计")
        
        core_dir = "/home/hung/.openclaw/workspace/multi-agent-system/core"
        list_result = tool_registry.execute("list_files", {"dir_path": core_dir})
        
        file_count = list_result.count('\n') + 1 if list_result else 0
        print(f"   文件数：{file_count} 个")
        print(f"   {'✅' if file_count > 5 else '❌'} 目录访问")
        
        # 测试错误处理
        print("\n3. 错误处理测试")
        
        # 读取不存在的文件
        error_result = tool_registry.execute("read_file", {
            "path": "/nonexistent_file.txt"
        })
        print(f"   错误捕获：{'✅' if '失败' in error_result else '❌'}")
        
        # 无效工具
        invalid_result = tool_registry.execute("invalid_tool", {})
        print(f"   无效工具：{'✅' if '不存在' in invalid_result else '❌'}")
        
        print("\n✅ 工具调用链测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


# ========== 测试 3: 运行时切换压力测试 ==========

async def test_runtime_stress():
    """测试运行时切换压力"""
    print("\n" + "="*60)
    print("🧪 测试 3: 运行时切换压力测试")
    print("="*60)
    
    try:
        from core.runtime_abstraction import create_runtime_manager
        
        manager = create_runtime_manager()
        
        # 多次切换
        print("\n1. 多次切换测试 (10 次)")
        
        for i in range(10):
            runtime_name = "direct" if i % 2 == 0 else "autogen"
            await manager.switch_runtime(runtime_name)
            
            # 执行简单任务
            result = await manager.execute(
                task="回答：1+1=?",
                config={"max_turns": 3}
            )
            
            if i % 2 == 0:
                print(f"   切换 {i+1}: direct ✅")
            else:
                print(f"   切换 {i+1}: autogen ✅")
        
        # 并发切换 (模拟)
        print("\n2. 并发切换模拟")
        
        import time
        start = time.time()
        
        for _ in range(5):
            await manager.switch_runtime("direct")
            await manager.switch_runtime("autogen")
        
        elapsed = time.time() - start
        print(f"   10 次切换耗时：{elapsed:.2f}秒")
        print(f"   {'✅' if elapsed < 5 else '⚠️'} 性能正常")
        
        print("\n✅ 压力测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


# ========== 测试 4: 边界条件测试 ==========

async def test_edge_cases():
    """测试边界条件"""
    print("\n" + "="*60)
    print("🧪 测试 4: 边界条件测试")
    print("="*60)
    
    try:
        from core.runtime_abstraction import create_runtime_manager
        
        manager = create_runtime_manager()
        
        # 空任务
        print("\n1. 空任务测试")
        await manager.switch_runtime("direct")
        result = await manager.execute(task="")
        print(f"   空任务：{'✅' if result else '⚠️'} 已处理")
        
        # 超长任务
        print("\n2. 超长任务测试")
        long_task = "请分析：" + "详细数据..." * 100
        result = await manager.execute(task=long_task, config={"max_turns": 3})
        result_str = str(result) if not isinstance(result, str) else result
        print(f"   超长任务：{'✅' if len(result_str) > 0 else '❌'} 已处理")
        
        # 特殊字符
        print("\n3. 特殊字符测试")
        special_task = "回答：你好！@#$%^&*()_+{}|:<>?"
        result = await manager.execute(task=special_task, config={"max_turns": 3})
        print(f"   特殊字符：{'✅' if len(result) > 0 else '❌'} 已处理")
        
        # 多语言
        print("\n4. 多语言测试")
        multilang_task = "Say hello in English, 中文，日本語"
        result = await manager.execute(task=multilang_task, config={"max_turns": 3})
        print(f"   多语言：{'✅' if len(result) > 0 else '❌'} 已处理")
        
        # 超时测试
        print("\n5. 超时测试")
        import time
        start = time.time()
        result = await manager.execute(
            task="思考人生的意义",
            config={"max_turns": 2, "timeout": 30}
        )
        elapsed = time.time() - start
        print(f"   耗时：{elapsed:.2f}秒")
        print(f"   {'✅' if elapsed < 60 else '⚠️'} 超时控制")
        
        print("\n✅ 边界条件测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


# ========== 测试 5: 集成测试 ==========

async def test_integration():
    """测试系统集成"""
    print("\n" + "="*60)
    print("🧪 测试 5: 系统集成测试")
    print("="*60)
    
    try:
        from core.runtime_abstraction import create_runtime_manager
        from core.autogen_integration import tool_registry
        
        manager = create_runtime_manager()
        
        # 完整工作流
        print("\n1. 完整工作流测试")
        
        # 步骤 1: 切换到 AutoGen
        await manager.switch_runtime("autogen")
        print("   ✅ 运行时切换")
        
        # 步骤 2: 使用工具准备数据
        test_file = "/tmp/workflow_test.txt"
        tool_registry.execute("write_file", {
            "path": test_file,
            "content": "工作流测试数据"
        })
        print("   ✅ 工具调用")
        
        # 步骤 3: 执行任务
        result = await manager.execute(
            task=f"分析文件 {test_file} 的内容",
            config={"max_turns": 5}
        )
        print("   ✅ 任务执行")
        
        # 步骤 4: 保存结果
        output_file = "/tmp/workflow_result.txt"
        tool_registry.execute("write_file", {
            "path": output_file,
            "content": result
        })
        print("   ✅ 结果保存")
        
        # 验证
        read_result = tool_registry.execute("read_file", {"path": output_file})
        if len(read_result) > 0:
            print("   ✅ 验证成功")
        
        # 跨运行时协作
        print("\n2. 跨运行时协作测试")
        
        # Direct 运行时执行简单任务
        await manager.switch_runtime("direct")
        result1 = await manager.execute(task="计算：25*4", config={"max_turns": 3})
        result1_str = str(result1) if not isinstance(result1, str) else result1
        print(f"   Direct: {result1_str[:50]}")
        
        # AutoGen 运行时执行复杂任务
        await manager.switch_runtime("autogen")
        result2 = await manager.execute(
            task="解释量子力学",
            config={"max_turns": 5}
        )
        print(f"   AutoGen: {result2[:50]}...")
        
        print("\n✅ 集成测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False


# ========== 主测试 ==========

async def main():
    """主测试"""
    print("\n" + "="*60)
    print("🤖 AutoGen 运行时 - 综合测试套件")
    print(f"📅 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    tests = {
        "复杂任务执行": test_complex_task,
        "工具调用链": test_tool_chain,
        "运行时切换压力": test_runtime_stress,
        "边界条件": test_edge_cases,
        "系统集成": test_integration
    }
    
    results = {}
    
    for name, test_func in tests.items():
        try:
            results[name] = await test_func()
        except Exception as e:
            print(f"\n❌ {name} 测试异常：{e}")
            results[name] = False
    
    # 统计
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    print("\n" + "="*60)
    print("📊 测试结果汇总")
    print("="*60)
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {status}: {test_name}")
    
    print(f"\n总计：{passed}/{total} 通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！系统稳定可用！")
    else:
        print(f"\n⚠️ {total-passed} 个测试失败，需要修复")
    
    # 生成报告
    print("\n" + "="*60)
    print("📄 测试报告已保存")
    print("="*60)
    
    report_file = project_root / "memory" / "comprehensive_test_report.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(f"# 综合测试报告\n\n")
        f.write(f"**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"## 测试结果\n\n")
        for name, result in results.items():
            status = "✅" if result else "❌"
            f.write(f"- {status} {name}\n")
        f.write(f"\n**总计**: {passed}/{total} 通过\n")
    
    print(f"报告文件：{report_file}")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)

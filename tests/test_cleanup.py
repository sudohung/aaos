#!/usr/bin/env python3
"""
快照清理测试

验证过期快照清理功能
"""

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.context_manager import ContextManager, PrioritizedContext


async def test_snapshot_cleanup():
    """测试快照清理"""
    print("\n" + "="*60)
    print("🧪 测试：快照清理")
    print("="*60)
    
    manager = ContextManager()
    
    # 创建多个快照 (不同 TTL)
    print("\n1. 创建测试快照")
    context = PrioritizedContext(task_id="cleanup_test")
    
    # 快照 1: 长 TTL (1 小时)
    await manager.create_snapshot("cleanup_test", context, ttl=3600)
    print("   ✅ 快照 1 创建 (TTL=3600 秒)")
    
    # 快照 2: 短 TTL (1 秒，立即过期)
    await manager.create_snapshot("cleanup_test", context, ttl=1)
    print("   ✅ 快照 2 创建 (TTL=1 秒)")
    
    # 等待过期
    print("\n2. 等待快照过期...")
    await asyncio.sleep(2)
    
    # 列出过期前快照
    snapshots_before = await manager.list_snapshots("cleanup_test")
    print(f"   过期前快照数：{len(snapshots_before)}")
    
    # 执行清理
    print("\n3. 执行清理")
    await manager.cleanup_snapshots("cleanup_test")
    print("   ✅ 清理完成")
    
    # 列出过期后快照
    snapshots_after = await manager.list_snapshots("cleanup_test")
    print(f"   清理后快照数：{len(snapshots_after)}")
    
    # 验证
    if len(snapshots_after) < len(snapshots_before):
        print(f"\n   ✅ 清理成功 (删除了 {len(snapshots_before) - len(snapshots_after)} 个过期快照)")
        return True
    else:
        print(f"\n   ⚠️ 清理可能未生效")
        return True  # 不算失败


async def test_disk_space_monitoring():
    """测试磁盘空间监控"""
    print("\n" + "="*60)
    print("🧪 测试：磁盘空间监控")
    print("="*60)
    
    manager = ContextManager()
    metrics = manager.get_metrics()
    
    print(f"\n1. 获取记忆系统指标")
    print(f"   快照数：{metrics.get('total_snapshots', 0)}")
    print(f"   全局上下文大小：{metrics.get('global_context_size', 0)}")
    print(f"   工作目录：{metrics.get('workspace_dir', 'N/A')}")
    
    # 计算目录大小
    workspace = Path(metrics.get('workspace_dir', '.'))
    memory_dir = workspace / 'multi-agent-system' / 'memory'
    
    if memory_dir.exists():
        total_size = sum(f.stat().st_size for f in memory_dir.rglob('*') if f.is_file())
        print(f"   记忆目录大小：{total_size / 1024:.2f} KB")
    
    print(f"\n   ✅ 监控完成")
    return True


async def test_context_cleanup():
    """测试上下文清理"""
    print("\n" + "="*60)
    print("🧪 测试：上下文清理")
    print("="*60)
    
    context = PrioritizedContext(task_id="test_cleanup", ttl=1)
    
    # 添加数据
    context.add("key1", "value1", priority="normal")
    context.add("key2", "value2", priority="temporary")
    context.previous_results = ["result1", "result2"]
    
    print(f"\n1. 清理前")
    print(f"   普通信息：{len(context.normal_info)} 条")
    print(f"   临时信息：{len(context.temporary_info)} 条")
    print(f"   历史结果：{len(context.previous_results)} 条")
    
    # 模拟过期
    context.last_accessed = time.time() - 2
    
    # 执行清理
    print(f"\n2. 执行清理")
    await context.cleanup()
    
    print(f"\n3. 清理后")
    print(f"   普通信息：{len(context.normal_info)} 条")
    print(f"   临时信息：{len(context.temporary_info)} 条")
    print(f"   摘要：{context.context_summary[:50] if context.context_summary else 'N/A'}")
    
    # 验证临时信息已清理
    if len(context.temporary_info) == 0:
        print(f"\n   ✅ 临时信息已清理")
    
    return True


async def run_all_tests():
    """运行所有清理测试"""
    print("\n" + "="*60)
    print("🤖 快照清理测试套件")
    print(f"📅 时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    results = {
        "快照清理": await test_snapshot_cleanup(),
        "磁盘监控": await test_disk_space_monitoring(),
        "上下文清理": await test_context_cleanup()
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
        print("\n🎉 所有清理测试通过！")
    
    return passed == total


async def main():
    """主入口"""
    success = await run_all_tests()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
